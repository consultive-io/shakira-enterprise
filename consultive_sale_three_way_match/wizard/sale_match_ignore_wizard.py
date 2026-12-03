from odoo import fields, models


class SaleMatchIgnoreWizard(models.TransientModel):
    _name = 'sale.match.ignore.wizard'
    _description = "Ignore Three-Way Match Lines"

    line_ids = fields.Many2many('sale.order.line', string="Order Lines", required=True)
    line_count = fields.Integer(compute='_compute_line_count')
    reason = fields.Text(string="Reason")

    def _compute_line_count(self):
        for wizard in self:
            wizard.line_count = len(wizard.line_ids)

    def action_confirm(self):
        self.ensure_one()
        self.line_ids._three_way_ignore(self.reason)
        return {'type': 'ir.actions.client', 'tag': 'soft_reload'}
