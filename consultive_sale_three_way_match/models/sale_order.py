from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    three_way_anomaly_count = fields.Integer(
        string="Match Anomalies", compute='_compute_three_way_anomaly_count')

    def _compute_three_way_anomaly_count(self):
        Anomaly = self.env['sale.match.anomaly']
        confirmed = self.filtered(lambda o: o.state == 'sale' and o.id)
        counts = {}
        if confirmed:
            groups = Anomaly._read_group(
                [('order_id', 'in', confirmed.ids), ('has_anomaly', '=', True), ('is_ignored', '=', False),
                 ('product_type', '=', 'consu')],
                ['order_id'], ['__count'],
            )
            counts = {order.id: count for order, count in groups}
        for order in self:
            order.three_way_anomaly_count = counts.get(order.id, 0)

    def action_view_three_way_anomalies(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'consultive_sale_three_way_match.action_sale_match_anomaly')
        action['domain'] = [('order_id', '=', self.id)]
        action['context'] = {'search_default_anomalies': 1, 'search_default_not_ignored': 1,
                             'search_default_goods': 1}
        return action
