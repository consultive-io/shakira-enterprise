from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError


DATE_RANGES = [
    ('today', 'Today'),
    ('yesterday', 'Yesterday'),
    ('this_week', 'This Week'),
    ('last_week', 'Last Week'),
    ('this_month', 'This Month'),
    ('last_month', 'Last Month'),
    ('this_year', 'This Year'),
    ('custom', 'Custom Date Range'),
]


class BomInvReportWizard(models.TransientModel):
    _name = 'bom.inv.report.wizard'
    _description = 'BoM Component Inventory Report Filter Wizard'
    _transient_max_hours = 24.0 * 7

    date_range = fields.Selection(
        DATE_RANGES,
        string='Date Range',
        default='this_month',
        required=True,
    )
    date_from = fields.Date(
        string='Date From',
        required=True,
        default=lambda self: fields.Date.context_today(self).replace(day=1),
    )
    date_to = fields.Date(
        string='Date To',
        required=True,
        default=lambda self: fields.Date.context_today(self),
    )
    product_ids = fields.Many2many(
        'product.product',
        'bom_inv_wiz_product_rel',
        'wizard_id',
        'product_id',
        string='Finished Products',
        domain="[('type', '=', 'consu'), ('is_storable', '=', True), '|', ('company_id', '=', False), ('company_id', 'in', company_ids)]",
        help='Optional. Select single or multiple finished products. Overrides Category filter.',
    )
    categ_ids = fields.Many2many(
        'product.category',
        'bom_inv_wiz_categ_rel',
        'wizard_id',
        'categ_id',
        string='Product Categories',
        help='Optional. Select single or multiple categories (used if no specific Products or BoMs are chosen). Leave all empty to auto-loop all BoMs.',
    )
    bom_ids = fields.Many2many(
        'mrp.bom',
        'bom_inv_wiz_bom_rel',
        'wizard_id',
        'bom_id',
        string='Bills of Materials',
        domain="['|', ('company_id', '=', False), ('company_id', 'in', company_ids)]",
        help='Optional. Select specific BoM(s) directly, or leave empty to auto-loop all matching BoMs.',
    )
    warehouse_ids = fields.Many2many(
        'stock.warehouse',
        'bom_inv_wiz_warehouse_rel',
        'wizard_id',
        'warehouse_id',
        string='Warehouses',
        domain="[('company_id', 'in', company_ids)]",
        help='Leave empty for All Warehouses Consolidated, or select warehouses to view each separately.',
    )
    company_ids = fields.Many2many(
        'res.company',
        'bom_inv_wiz_company_rel',
        'wizard_id',
        'company_id',
        string='Companies',
        default=lambda self: self.env.companies,
        required=True,
    )

    @api.model
    def _range_dates(self, key, today=None):
        today = today or fields.Date.context_today(self)
        if key == 'today':
            return today, today
        if key == 'yesterday':
            d = today - timedelta(days=1)
            return d, d
        if key == 'this_week':
            start = today - timedelta(days=today.weekday())
            return start, today
        if key == 'last_week':
            start = today - timedelta(days=today.weekday() + 7)
            return start, start + timedelta(days=6)
        if key == 'this_month':
            return today.replace(day=1), today
        if key == 'last_month':
            end = today.replace(day=1) - timedelta(days=1)
            return end.replace(day=1), end
        if key == 'this_year':
            return today.replace(month=1, day=1), today
        return None, None

    @api.onchange('date_range')
    def _onchange_date_range(self):
        if self.date_range and self.date_range != 'custom':
            d_from, d_to = self._range_dates(self.date_range)
            if d_from and d_to:
                self.date_from = d_from
                self.date_to = d_to

    @api.onchange('product_ids')
    def _onchange_product_ids(self):
        if self.product_ids:
            self.categ_ids = [(5, 0, 0)]

    @api.onchange('bom_ids')
    def _onchange_bom_ids(self):
        if self.bom_ids:
            self.product_ids = [(5, 0, 0)]
            self.categ_ids = [(5, 0, 0)]

    @api.model_create_multi
    def create(self, vals_list):
        recs = super().create(vals_list)
        for rec in recs:
            rec._normalize_selection_priority()
        return recs

    def write(self, vals):
        res = super().write(vals)
        for rec in self:
            rec._normalize_selection_priority()
        return res

    def _normalize_selection_priority(self):
        if self.bom_ids and (self.product_ids or self.categ_ids):
            super(BomInvReportWizard, self).write({
                'product_ids': [(5, 0, 0)],
                'categ_ids': [(5, 0, 0)],
            })
        elif self.product_ids and self.categ_ids:
            super(BomInvReportWizard, self).write({
                'categ_ids': [(5, 0, 0)],
            })

    @api.onchange('company_ids')
    def _onchange_company_ids(self):
        allowed = self.company_ids & self.env.companies
        if not allowed:
            allowed = self.env.companies
            self.company_ids = allowed
        if self.warehouse_ids:
            self.warehouse_ids = self.warehouse_ids.filtered(
                lambda w: w.company_id in allowed
            )

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for rec in self:
            if not rec.date_from or not rec.date_to:
                raise UserError(_('Date From and Date To are mandatory.'))
            if rec.date_from > rec.date_to:
                raise UserError(_('Date From cannot be after Date To.'))

    def _get_scoped_warehouses(self):
        self.ensure_one()
        allowed_companies = (self.company_ids & self.env.companies) or self.env.companies
        allowed_ids = allowed_companies.ids
        if self.warehouse_ids:
            warehouses = self.warehouse_ids.filtered(
                lambda w: w.company_id.id in allowed_ids
            )
            if not warehouses:
                raise UserError(
                    _('Selected warehouse(s) do not belong to your active company.')
                )
            return warehouses.sorted(key=lambda w: (w.company_id.name, w.name))
        warehouses = self.env['stock.warehouse'].search(
            [('company_id', 'in', allowed_ids)],
            order='company_id, name',
        )
        if not warehouses:
            raise UserError(_('No warehouses found for the active company.'))
        return warehouses

    def _get_scoped_fg_boms(self, company_id):
        """Return list of (fg_product, mrp.bom) for a company following auto-loop or explicit filter."""
        self.ensure_one()
        bom_env = self.env['mrp.bom']
        prod_env = self.env['product.product']
        bom_company_domain = ['|', ('company_id', '=', False), ('company_id', '=', company_id)]
        prod_company_domain = [
            ('type', '=', 'consu'),
            ('is_storable', '=', True),
            '|',
            ('company_id', '=', False),
            ('company_id', '=', company_id),
        ]

        pairs = []
        if self.bom_ids:
            scoped_boms = self.bom_ids.filtered(
                lambda b: not b.company_id or b.company_id.id == company_id
            )
            for bom in scoped_boms:
                if bom.product_id:
                    if not bom.product_id.company_id or bom.product_id.company_id.id == company_id:
                        pairs.append((bom.product_id, bom))
                elif bom.product_tmpl_id:
                    for v in bom.product_tmpl_id.product_variant_ids:
                        if not v.company_id or v.company_id.id == company_id:
                            pairs.append((v, bom))
            return pairs

        if self.product_ids:
            fg_prods = self.product_ids.filtered(
                lambda p: not p.company_id or p.company_id.id == company_id
            )
        elif self.categ_ids:
            fg_prods = prod_env.search(
                prod_company_domain + [('categ_id', 'child_of', self.categ_ids.ids)],
                order='categ_id, name, id',
            )
        else:
            # System auto-loops all active BoMs for the active company
            all_boms = bom_env.search(bom_company_domain, order='product_tmpl_id, sequence, id')
            fg_prods = prod_env.search(
                prod_company_domain + [('product_tmpl_id', 'in', all_boms.mapped('product_tmpl_id').ids)],
                order='categ_id, name, id',
            )

        if not fg_prods:
            return []

        all_boms = bom_env.search(
            bom_company_domain + [('product_tmpl_id', 'in', fg_prods.mapped('product_tmpl_id').ids)],
            order='sequence, id',
        )
        boms_by_tmpl = {}
        for bom in all_boms:
            boms_by_tmpl.setdefault(bom.product_tmpl_id.id, []).append(bom)

        for prod in fg_prods:
            for bom in boms_by_tmpl.get(prod.product_tmpl_id.id, []):
                if not bom.product_id or bom.product_id.id == prod.id:
                    pairs.append((prod, bom))
        return pairs

    def action_run_dashboard(self):
        self.ensure_one()
        self._check_dates()
        count = self.env['bom.inv.report.line']._generate_for_wizard(self)
        if not count:
            raise UserError(_('No BoM components matched your selected filters.'))
        if self.env.context.get('from_bom_inv_dashboard'):
            return {'type': 'ir.actions.act_window_close'}
        return {
            'type': 'ir.actions.client',
            'tag': 'bom_inv_report_consultive.bom_inv_dashboard',
            'name': _('BoM Component Inventory & Ready to Make'),
            'target': 'main',
        }

    def action_download_excel(self):
        self.ensure_one()
        self._check_dates()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/bom_inv_report_consultive/download/{self.id}',
            'target': 'self',
        }
