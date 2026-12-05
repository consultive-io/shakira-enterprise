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


class MoReportWizard(models.TransientModel):
    _name = 'mo.report.wizard'
    _description = 'Manufacturing Production Report Filter Wizard'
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
    hide_zero_days = fields.Boolean(
        string='Hide Days Without Activity',
        default=True,
        help='Show only dates with Production, Delivery, or other stock movements inside collapsible rows.',
    )
    product_ids = fields.Many2many(
        'product.product',
        'mo_report_wiz_product_rel',
        'wizard_id',
        'product_id',
        string='Products',
        domain="[('type', '=', 'consu'), ('is_storable', '=', True), '|', ('company_id', '=', False), ('company_id', 'in', company_ids)]",
        help='Search single or multiple products. Leave empty to filter by Product Category instead.',
    )
    categ_ids = fields.Many2many(
        'product.category',
        'mo_report_wiz_categ_rel',
        'wizard_id',
        'categ_id',
        string='Product Categories',
        help='Search single or multiple categories (used when no specific products are selected).',
    )
    warehouse_ids = fields.Many2many(
        'stock.warehouse',
        'mo_report_wiz_warehouse_rel',
        'wizard_id',
        'warehouse_id',
        string='Warehouses',
        domain="[('company_id', 'in', company_ids)]",
        help='Optional. Leave empty to show all warehouses in the active company.',
    )
    company_ids = fields.Many2many(
        'res.company',
        'mo_report_wiz_company_rel',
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

    @api.model_create_multi
    def create(self, vals_list):
        recs = super().create(vals_list)
        for rec in recs:
            if rec.product_ids and rec.categ_ids:
                super(MoReportWizard, rec).write({'categ_ids': [(5, 0, 0)]})
        return recs

    def write(self, vals):
        res = super().write(vals)
        for rec in self:
            if rec.product_ids and rec.categ_ids:
                super(MoReportWizard, rec).write({'categ_ids': [(5, 0, 0)]})
        return res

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

    def _validate_inputs(self):
        self.ensure_one()
        self._check_dates()
        if not self.product_ids and not self.categ_ids:
            raise UserError(
                _('Please select at least one Product or Product Category.')
            )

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

    def _get_scoped_products(self):
        self.ensure_one()
        self._validate_inputs()
        allowed_ids = (self.company_ids & self.env.companies).ids or self.env.companies.ids
        base_domain = [
            ('type', '=', 'consu'),
            ('is_storable', '=', True),
            '|',
            ('company_id', '=', False),
            ('company_id', 'in', allowed_ids),
        ]
        if self.product_ids:
            products = self.product_ids.filtered(
                lambda p: not p.company_id or p.company_id.id in allowed_ids
            )
        else:
            products = self.env['product.product'].search(
                base_domain + [('categ_id', 'child_of', self.categ_ids.ids)],
                order='categ_id, name, id',
            )
        if not products:
            raise UserError(_('No storable products matched your filter criteria.'))
        return products

    def action_run_dashboard(self):
        self.ensure_one()
        self._validate_inputs()
        self.env['mo.report.line']._generate_for_wizard(self)
        if self.env.context.get('from_mo_dashboard'):
            return {'type': 'ir.actions.act_window_close'}
        return {
            'type': 'ir.actions.client',
            'tag': 'custom_mo_report_consultive.mo_dashboard',
            'name': _('Manufacturing Production & Delivery Report'),
            'target': 'main',
        }

    def action_download_excel(self):
        self.ensure_one()
        self._validate_inputs()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/custom_mo_report_consultive/download/{self.id}',
            'target': 'self',
        }
