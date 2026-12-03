from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    # Ignore flag for the three-way match dashboard. The quantities at the time
    # of ignoring are snapshotted: if any of them changes afterwards the line
    # is considered "not ignored" again and re-appears on the dashboard.
    three_way_ignored = fields.Boolean(string="Ignored in 3-Way Match", copy=False)
    three_way_ignore_reason = fields.Text(string="Ignore Reason", copy=False)
    three_way_ignored_by_id = fields.Many2one('res.users', string="Ignored By", copy=False)
    three_way_ignored_on = fields.Datetime(string="Ignored On", copy=False)
    three_way_ignored_qty_ordered = fields.Float(digits='Product Unit', copy=False)
    three_way_ignored_qty_delivered = fields.Float(digits='Product Unit', copy=False)
    three_way_ignored_qty_invoiced = fields.Float(digits='Product Unit', copy=False)

    def _three_way_ignore(self, reason=False):
        now = fields.Datetime.now()
        for line in self:
            line.write({
                'three_way_ignored': True,
                'three_way_ignore_reason': reason or False,
                'three_way_ignored_by_id': self.env.uid,
                'three_way_ignored_on': now,
                'three_way_ignored_qty_ordered': line.product_uom_qty,
                'three_way_ignored_qty_delivered': line.qty_delivered,
                'three_way_ignored_qty_invoiced': line.qty_invoiced,
            })

    def _three_way_unignore(self):
        self.write({
            'three_way_ignored': False,
            'three_way_ignore_reason': False,
            'three_way_ignored_by_id': False,
            'three_way_ignored_on': False,
            'three_way_ignored_qty_ordered': 0.0,
            'three_way_ignored_qty_delivered': 0.0,
            'three_way_ignored_qty_invoiced': 0.0,
        })
