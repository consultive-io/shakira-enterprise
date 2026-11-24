# -*- coding: utf-8 -*-
from datetime import datetime, time, timedelta
import pytz

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


DATE_RANGES = [
    ('today', 'Today'),
    ('yesterday', 'Yesterday'),
    ('this_week', 'This Week'),
    ('last_week', 'Last Week'),
    ('this_month', 'This Month'),
    ('last_month', 'Last Month'),
    ('this_quarter', 'This Quarter'),
    ('last_quarter', 'Last Quarter'),
    ('this_year', 'This Year'),
    ('last_year', 'Last Year'),
    ('last_7', 'Last 7 Days'),
    ('last_30', 'Last 30 Days'),
    ('last_90', 'Last 90 Days'),
    ('custom', 'Custom'),
]


def _range_dates(code, today):
    """(date_from, date_to) of a preset relative to ``today``."""
    if code == 'today':
        return today, today
    if code == 'yesterday':
        d = today - timedelta(days=1)
        return d, d
    if code in ('this_week', 'last_week'):
        start = today - timedelta(days=today.weekday())
        if code == 'last_week':
            start -= timedelta(days=7)
        return start, start + timedelta(days=6)
    if code in ('this_month', 'last_month'):
        start = today.replace(day=1)
        if code == 'last_month':
            start -= relativedelta(months=1)
        return start, start + relativedelta(months=1, days=-1)
    if code in ('this_quarter', 'last_quarter'):
        start = today.replace(month=3 * ((today.month - 1) // 3) + 1, day=1)
        if code == 'last_quarter':
            start -= relativedelta(months=3)
        return start, start + relativedelta(months=3, days=-1)
    if code in ('this_year', 'last_year'):
        start = today.replace(month=1, day=1)
        if code == 'last_year':
            start -= relativedelta(years=1)
        return start, start.replace(month=12, day=31)
    days = {'last_7': 6, 'last_30': 29, 'last_90': 89}.get(code)
    if days is not None:
        return today - timedelta(days=days), today
    return None


class StockReportWizard(models.TransientModel):
    _name = 'stock.report.wizard'
    _description = 'Stock Report Wizard'
    _order = 'id desc'
    # The dashboard downloads re-read this record, so keep it for a week
    # instead of the default 1 hour transient lifetime (404 on download).
    _transient_max_hours = 24.0 * 7

    date_range = fields.Selection(
        DATE_RANGES, string='Date Range', default='this_month',
        help='Quick period. Editing the dates by hand switches this to Custom.')
    hide_zero_days = fields.Boolean(
        string='Hide Zero Transaction Days', default=True,
        help='Skip days that have no transaction (balance is still carried '
             'forward). Turn off to list every date of the period.')
    favorite_id = fields.Many2one(
        'stock.report.favorite', string='Favorites',
        domain=lambda self: [('user_id', '=', self.env.uid)],
        help='Load a saved set of filters.')
    favorite_default = fields.Boolean(string='Default filter')
    favorite_name = fields.Char(
        string='Save current filters as',
        help='Name for the favorite. Saving an existing name updates it.')
    date_from = fields.Date(
        string='From Date', required=True,
        default=lambda self: fields.Date.context_today(self).replace(day=1))
    date_to = fields.Date(
        string='To Date', required=True,
        default=lambda self: _range_dates(
            'this_month', fields.Date.context_today(self))[1])
    datetime_from = fields.Datetime(
        string='From Date with Time',
        help='Optional precision window for the Details report. '
             'Defaults to the start of From Date.')
    datetime_to = fields.Datetime(
        string='To Date with Time',
        help='Optional precision window for the Details report. '
             'Defaults to the end of To Date.')
    categ_ids = fields.Many2many(
        'product.category', string='Product Categories')
    product_ids = fields.Many2many('product.product', string='Products')
    bom_ids = fields.Many2many('mrp.bom', string='Bills of Materials')
    warehouse_ids = fields.Many2many('stock.warehouse', string='Warehouses')
    # Companies ticked in the switcher when the wizard was opened. Stored,
    # because the Excel download is a plain HTTP request that does not carry
    # the switcher selection.
    company_ids = fields.Many2many(
        'res.company', 'stock_report_wizard_company_rel', 'wizard_id',
        'company_id', string='Companies',
        default=lambda self: self.env.companies)

    # ------------------------------------------------------------------
    # Spec rules
    # ------------------------------------------------------------------

    # Rules: BOM wins over everything. Categories come first: with
    # categories chosen, the product picker only offers their products and
    # no product means "all products of those categories". Products chosen
    # directly (no category) lock the category field, which is then ignored.

    @api.onchange('bom_ids')
    def _onchange_bom_ids(self):
        """BOM has first priority: product and category are emptied."""
        if self.bom_ids:
            self.product_ids = self.env['product.product']
            self.categ_ids = self.env['product.category']

    @api.onchange('categ_ids')
    def _onchange_categ_ids(self):
        """Drop selected products that are no longer inside the categories."""
        if self.categ_ids and self.product_ids:
            paths = [c.parent_path for c in self.categ_ids if c.parent_path]
            self.product_ids = self.product_ids.filtered(
                lambda p: any(
                    (p.categ_id.parent_path or '').startswith(path)
                    for path in paths))

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        fav = self.env['stock.report.favorite'].search([
            ('user_id', '=', self.env.uid), ('is_default', '=', True)],
            limit=1)
        if fav:
            vals = {
                'favorite_id': fav.id, 'favorite_name': fav.name,
                'favorite_default': True,
                'categ_ids': [(6, 0, fav.categ_ids.ids)],
                'product_ids': [(6, 0, fav.product_ids.ids)],
                'bom_ids': [(6, 0, fav.bom_ids.ids)],
                'warehouse_ids': [(6, 0, fav.warehouse_ids.ids)],
                'date_range': fav.date_range or 'custom',
            }
            if fav.date_range and fav.date_range != 'custom':
                vals['date_from'], vals['date_to'] = _range_dates(
                    fav.date_range, fields.Date.context_today(self))
            elif fav.date_from and fav.date_to:
                vals['date_from'], vals['date_to'] = fav.date_from, fav.date_to
            res.update({k: v for k, v in vals.items() if k in fields_list})
        return res

    @api.onchange('date_range')
    def _onchange_date_range(self):
        if self.date_range and self.date_range != 'custom':
            today = fields.Date.context_today(self)
            self.date_from, self.date_to = _range_dates(
                self.date_range, today)

    @api.onchange('date_from', 'date_to')
    def _onchange_dates_manual(self):
        if self.date_range and self.date_range != 'custom' \
                and self.date_from and self.date_to:
            expected = _range_dates(
                self.date_range, fields.Date.context_today(self))
            if expected != (self.date_from, self.date_to):
                self.date_range = 'custom'

    @api.onchange('favorite_id')
    def _onchange_favorite_id(self):
        fav = self.favorite_id
        if not fav:
            return
        self.categ_ids = fav.categ_ids
        self.product_ids = fav.product_ids
        self.bom_ids = fav.bom_ids
        self.warehouse_ids = fav.warehouse_ids
        self.favorite_name = fav.name
        self.favorite_default = fav.is_default
        if fav.date_range and fav.date_range != 'custom':
            self.date_range = fav.date_range
            self.date_from, self.date_to = _range_dates(
                fav.date_range, fields.Date.context_today(self))
        elif fav.date_from and fav.date_to:
            self.date_range = 'custom'
            self.date_from, self.date_to = fav.date_from, fav.date_to

    def _reopen(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Stock Report'),
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
            'context': {'dialog_size': 'large'},
        }

    def action_save_favorite(self):
        self.ensure_one()
        name = (self.favorite_name or '').strip()
        if not name:
            raise UserError(_('Enter a name to save the filters as a favorite.'))
        vals = {
            'name': name,
            'date_range': self.date_range or 'custom',
            'date_from': self.date_from,
            'date_to': self.date_to,
            'categ_ids': [(6, 0, self.categ_ids.ids)],
            'product_ids': [(6, 0, self.product_ids.ids)],
            'bom_ids': [(6, 0, self.bom_ids.ids)],
            'warehouse_ids': [(6, 0, self.warehouse_ids.ids)],
            'is_default': self.favorite_default,
        }
        Favorite = self.env['stock.report.favorite']
        fav = Favorite.search([
            ('user_id', '=', self.env.uid), ('name', '=', name)], limit=1)
        if fav:
            fav.write(vals)
        else:
            fav = Favorite.create(vals)
        if fav.is_default:
            Favorite.search([
                ('user_id', '=', self.env.uid), ('id', '!=', fav.id),
                ('is_default', '=', True)]).is_default = False
        self.favorite_id = fav
        return self._reopen()

    def action_clear_filters(self):
        """Reset every filter to its default (keeps the Default favorite out)."""
        self.ensure_one()
        today = fields.Date.context_today(self)
        date_from, date_to = _range_dates('this_month', today)
        self.write({
            'categ_ids': [(5, 0, 0)],
            'product_ids': [(5, 0, 0)],
            'bom_ids': [(5, 0, 0)],
            'warehouse_ids': [(5, 0, 0)],
            'favorite_id': False,
            'favorite_name': False,
            'favorite_default': False,
            'date_range': 'this_month',
            'date_from': date_from,
            'date_to': date_to,
            'hide_zero_days': True,
        })
        return self._reopen()

    def action_delete_favorite(self):
        self.ensure_one()
        self.favorite_id.unlink()
        self.favorite_name = False
        return self._reopen()

    # ------------------------------------------------------------------
    # Scopes
    # ------------------------------------------------------------------

    def _get_scoped_warehouses(self):
        """Selected warehouses, or all warehouses of the selected companies.

        "Selected companies" are the ones ticked in the company switcher
        (stored in ``company_ids``); warehouses of other companies are never used,
        even if they were picked earlier.
        """
        self.ensure_one()
        companies = self.company_ids or self.env.companies
        allowed = self.env['stock.warehouse'].search([
            ('company_id', 'in', companies.ids)])
        warehouses = (
            self.warehouse_ids & allowed if self.warehouse_ids else allowed)
        if not warehouses:
            raise UserError(_(
                'No warehouse available for the selected company.'))
        return warehouses

    def _get_scoped_products(self):
        self.ensure_one()
        if self.bom_ids:
            # Highest priority: finished products of the selected BOMs plus
            # their components, so consumption is reported too.
            tmpl_ids = self.bom_ids.mapped('product_tmpl_id').ids
            finished = self.env['product.product'].with_context(
                active_test=False).search([
                    ('product_tmpl_id', 'in', tmpl_ids)])
            return finished | self.bom_ids.bom_line_ids.product_id
        if self.product_ids:
            return self.product_ids
        if self.categ_ids:
            # Include sub-categories (category-wise search)
            categs = self.env['product.category']
            for categ in self.categ_ids:
                categs |= self.env['product.category'].search([
                    ('parent_path', '=like', f"{categ.parent_path}%")])
            return self.env['product.product'].search([
                ('categ_id', 'in', categs.ids),
                ('type', '!=', 'service'),
            ])
        raise UserError(_(
            'Select at least a Product Category, a Product or a BOM.'))

    def _user_tz(self):
        self.ensure_one()
        tz_name = self.env.context.get('tz') or self.env.user.tz or 'UTC'
        try:
            return pytz.timezone(tz_name)
        except pytz.UnknownTimeZoneError:
            return pytz.utc

    def _local_midnight_utc(self, day):
        """Naive UTC datetime of local midnight of ``day`` in the user tz."""
        local = self._user_tz().localize(datetime.combine(day, time.min))
        return local.astimezone(pytz.utc).replace(tzinfo=None)

    def _get_dt_from(self):
        self.ensure_one()
        if self.datetime_from:
            return self.datetime_from.replace(tzinfo=None)
        return self._local_midnight_utc(self.date_from)

    def _get_dt_to(self):
        self.ensure_one()
        if self.datetime_to:
            return self.datetime_to.replace(tzinfo=None)
        return self._local_midnight_utc(
            self.date_to + timedelta(days=1))  # exclusive

    def _validate_dates(self):
        self.ensure_one()
        if self.date_from > self.date_to:
            raise UserError(_('From Date must be before To Date.'))

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _generate_lines(self):
        self._validate_dates()
        # touch scopes first so errors surface before any work
        self._get_scoped_warehouses()
        self._get_scoped_products()
        return self.env['stock.report.line']._generate_for_wizard(self)

    def action_run_dashboard(self):
        self._generate_lines()
        return {
            'type': 'ir.actions.client',
            'tag': 'consultive_stock_report.stock_dashboard',
            'name': _('Stock Dashboard'),
            'target': 'main',
        }

    def action_download_summary(self):
        self._generate_lines()
        return self._download_url('summary')

    def action_download_details(self):
        self._generate_lines()
        return self._download_url('details')

    def _download_url(self, kind):
        return {
            'type': 'ir.actions.act_url',
            'url': f'/consultive_stock_report/download/{kind}/{self.id}',
            'target': 'self',
        }
