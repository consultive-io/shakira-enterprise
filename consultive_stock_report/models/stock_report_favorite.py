# -*- coding: utf-8 -*-
from odoo import fields, models


class StockReportFavorite(models.Model):
    """A saved set of report filters (like Odoo's favorite searches).

    Private to the user who saved it. A preset date range is stored as the
    preset (so "This Month" stays "This Month"); only a custom range keeps
    its dates.
    """
    _name = 'stock.report.favorite'
    _description = 'Stock Report Favorite Filter'
    _order = 'name'

    name = fields.Char(required=True)
    user_id = fields.Many2one(
        'res.users', required=True, default=lambda self: self.env.user,
        ondelete='cascade')
    is_default = fields.Boolean(
        string='Default filter',
        help='Loaded automatically when the wizard opens.')
    date_range = fields.Char()
    date_from = fields.Date()
    date_to = fields.Date()
    categ_ids = fields.Many2many(
        'product.category', 'stock_report_favorite_categ_rel',
        'favorite_id', 'categ_id')
    product_ids = fields.Many2many(
        'product.product', 'stock_report_favorite_product_rel',
        'favorite_id', 'product_id')
    bom_ids = fields.Many2many(
        'mrp.bom', 'stock_report_favorite_bom_rel',
        'favorite_id', 'bom_id')
    warehouse_ids = fields.Many2many(
        'stock.warehouse', 'stock_report_favorite_wh_rel',
        'favorite_id', 'warehouse_id')
