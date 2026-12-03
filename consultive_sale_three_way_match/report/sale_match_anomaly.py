from odoo import _, fields, models
from odoo.exceptions import UserError

MATCH_STATUS = [
    ('match', "Matched"),
    ('over', "Greater"),
    ('under', "Less"),
]

# Quantities are compared after rounding to this many decimals so that float
# noise (e.g. 2.9999999 vs 3.0) is not reported as a mismatch.
QTY_PRECISION = 4


class SaleMatchAnomaly(models.Model):
    """Read-only SQL report: one row per confirmed sales order product line,
    comparing ordered / delivered / invoiced quantities.

    The row id is the sale.order.line id, so actions can map back 1:1.
    """
    _name = 'sale.match.anomaly'
    _description = "Sales Three-Way Match"
    _auto = False
    _rec_name = 'order_line_id'
    _order = 'date_order desc, order_id desc, id'

    _depends = {
        'sale.order': ['state', 'date_order', 'partner_id', 'user_id', 'team_id', 'company_id', 'name'],
        'sale.order.line': [
            'order_id', 'product_id', 'product_uom_id', 'product_uom_qty', 'qty_delivered',
            'qty_invoiced', 'display_type', 'is_downpayment',
            'three_way_ignored', 'three_way_ignore_reason', 'three_way_ignored_by_id',
            'three_way_ignored_on', 'three_way_ignored_qty_ordered',
            'three_way_ignored_qty_delivered', 'three_way_ignored_qty_invoiced',
        ],
        'product.product': ['product_tmpl_id'],
        'product.template': ['type'],
    }

    # --- Document info -------------------------------------------------------
    order_line_id = fields.Many2one('sale.order.line', string="Order Line", readonly=True)
    order_id = fields.Many2one('sale.order', string="Sales Order", readonly=True)
    date_order = fields.Datetime(string="Order Date", readonly=True)
    partner_id = fields.Many2one('res.partner', string="Customer", readonly=True)
    user_id = fields.Many2one('res.users', string="Salesperson", readonly=True)
    team_id = fields.Many2one('crm.team', string="Sales Team", readonly=True)
    company_id = fields.Many2one('res.company', string="Company", readonly=True)
    product_id = fields.Many2one('product.product', string="Product", readonly=True)
    product_type = fields.Selection(
        [('consu', "Goods"), ('service', "Service"), ('combo', "Combo")],
        string="Product Type", readonly=True)
    product_uom_id = fields.Many2one('uom.uom', string="Unit", readonly=True)

    # --- Quantities ----------------------------------------------------------
    qty_ordered = fields.Float(string="Ordered", digits='Product Unit', readonly=True)
    qty_delivered = fields.Float(string="Delivered", digits='Product Unit', readonly=True)
    qty_invoiced = fields.Float(string="Invoiced", digits='Product Unit', readonly=True)
    diff_delivered = fields.Float(
        string="Delivered − Ordered", digits='Product Unit', readonly=True)
    diff_invoiced = fields.Float(
        string="Invoiced − Ordered", digits='Product Unit', readonly=True)
    diff_invoiced_delivered = fields.Float(
        string="Invoiced − Delivered", digits='Product Unit', readonly=True)

    # --- Match results -------------------------------------------------------
    delivery_status = fields.Selection(
        MATCH_STATUS, string="Delivered vs Ordered", readonly=True,
        help="Matched: delivered = ordered. Greater: delivered > ordered. Less: delivered < ordered.")
    invoice_status = fields.Selection(
        MATCH_STATUS, string="Invoiced vs Ordered", readonly=True,
        help="Matched: invoiced = ordered. Greater: invoiced > ordered. Less: invoiced < ordered.")
    invoice_delivery_status = fields.Selection(
        MATCH_STATUS, string="Invoiced vs Delivered", readonly=True,
        help="Matched: invoiced = delivered. Greater: invoiced > delivered. Less: invoiced < delivered.")
    mismatch_order_delivery = fields.Boolean(string="Order ≠ Delivery", readonly=True)
    mismatch_order_invoice = fields.Boolean(string="Order ≠ Invoice", readonly=True)
    mismatch_delivery_invoice = fields.Boolean(string="Delivery ≠ Invoice", readonly=True)
    has_anomaly = fields.Boolean(string="Has Anomaly", readonly=True)
    anomaly_count = fields.Integer(
        string="# Mismatches", readonly=True,
        help="How many of the three comparisons fail on this line (0-3).")

    # --- Ignore --------------------------------------------------------------
    is_ignored = fields.Boolean(
        string="Ignored", readonly=True,
        help="Ignored by a user, and none of the quantities changed since then.")
    ignore_reason = fields.Text(string="Ignore Reason", readonly=True)
    ignored_by_id = fields.Many2one('res.users', string="Ignored By", readonly=True)
    ignored_on = fields.Datetime(string="Ignored On", readonly=True)

    # -------------------------------------------------------------------------
    # SQL
    # -------------------------------------------------------------------------
    def _get_access_rule_fields(self):
        return ('company_id', 'user_id')

    def _fetch_query(self, query, fields):
        # Same trick as sale.report: prefetch record-rule fields so access
        # checks don't trigger a reload of the whole view.
        if not self.env.su:
            fields = list(fields) + [self._fields[name] for name in self._get_access_rule_fields()]
        return super()._fetch_query(query, fields)

    def _where_lines(self):
        conditions = [
            "so.state = 'sale'",
            "sol.display_type IS NULL",
            "sol.product_id IS NOT NULL",
            "COALESCE(sol.is_downpayment, FALSE) = FALSE",
            "COALESCE(pt.type, 'consu') != 'combo'",
        ]
        # Shipping-cost lines (module `delivery`) are never "delivered".
        if 'is_delivery' in self.env['sale.order.line']._fields:
            conditions.append("COALESCE(sol.is_delivery, FALSE) = FALSE")
        return " AND ".join(conditions)

    @property
    def _table_query(self):
        p = QTY_PRECISION

        def rnd(expr):
            return f"ROUND(COALESCE({expr}, 0)::numeric, {p})"

        return f"""
            SELECT
                b.*,
                CASE WHEN b.d = b.o THEN 'match' WHEN b.d > b.o THEN 'over' ELSE 'under' END
                    AS delivery_status,
                CASE WHEN b.i = b.o THEN 'match' WHEN b.i > b.o THEN 'over' ELSE 'under' END
                    AS invoice_status,
                CASE WHEN b.i = b.d THEN 'match' WHEN b.i > b.d THEN 'over' ELSE 'under' END
                    AS invoice_delivery_status,
                (b.o != b.d) AS mismatch_order_delivery,
                (b.o != b.i) AS mismatch_order_invoice,
                (b.d != b.i) AS mismatch_delivery_invoice,
                (b.o != b.d OR b.o != b.i OR b.d != b.i) AS has_anomaly,
                ((b.o != b.d)::int + (b.o != b.i)::int + (b.d != b.i)::int) AS anomaly_count,
                (b.ign_flag AND b.ign_o = b.o AND b.ign_d = b.d AND b.ign_i = b.i) AS is_ignored
            FROM (
                SELECT
                    sol.id AS id,
                    sol.id AS order_line_id,
                    sol.order_id AS order_id,
                    so.date_order AS date_order,
                    so.partner_id AS partner_id,
                    so.user_id AS user_id,
                    so.team_id AS team_id,
                    so.company_id AS company_id,
                    sol.product_id AS product_id,
                    pt.type AS product_type,
                    sol.product_uom_id AS product_uom_id,
                    COALESCE(sol.product_uom_qty, 0) AS qty_ordered,
                    COALESCE(sol.qty_delivered, 0) AS qty_delivered,
                    COALESCE(sol.qty_invoiced, 0) AS qty_invoiced,
                    COALESCE(sol.qty_delivered, 0) - COALESCE(sol.product_uom_qty, 0) AS diff_delivered,
                    COALESCE(sol.qty_invoiced, 0) - COALESCE(sol.product_uom_qty, 0) AS diff_invoiced,
                    COALESCE(sol.qty_invoiced, 0) - COALESCE(sol.qty_delivered, 0) AS diff_invoiced_delivered,
                    sol.three_way_ignore_reason AS ignore_reason,
                    sol.three_way_ignored_by_id AS ignored_by_id,
                    sol.three_way_ignored_on AS ignored_on,
                    {rnd('sol.product_uom_qty')} AS o,
                    {rnd('sol.qty_delivered')} AS d,
                    {rnd('sol.qty_invoiced')} AS i,
                    COALESCE(sol.three_way_ignored, FALSE) AS ign_flag,
                    {rnd('sol.three_way_ignored_qty_ordered')} AS ign_o,
                    {rnd('sol.three_way_ignored_qty_delivered')} AS ign_d,
                    {rnd('sol.three_way_ignored_qty_invoiced')} AS ign_i
                FROM sale_order_line sol
                JOIN sale_order so ON so.id = sol.order_id
                LEFT JOIN product_product pp ON pp.id = sol.product_id
                LEFT JOIN product_template pt ON pt.id = pp.product_tmpl_id
                WHERE {self._where_lines()}
            ) b
        """

    # -------------------------------------------------------------------------
    # Actions
    # -------------------------------------------------------------------------
    def _get_lines(self):
        return self.env['sale.order.line'].browse(self.ids).exists()

    def action_ignore(self):
        if not self:
            raise UserError(_("Select at least one line to ignore."))
        return {
            'type': 'ir.actions.act_window',
            'name': _("Ignore Mismatch"),
            'res_model': 'sale.match.ignore.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_line_ids': [(6, 0, self._get_lines().ids)]},
        }

    def action_unignore(self):
        self._get_lines()._three_way_unignore()
        return {'type': 'ir.actions.client', 'tag': 'soft_reload'}

    def action_open_order(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': self.order_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
