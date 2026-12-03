import operator

from odoo import api, fields, models

_OPS = {
    '=': operator.eq, '!=': operator.ne, '>': operator.gt,
    '>=': operator.ge, '<': operator.lt, '<=': operator.le,
}


class AccountAccount(models.Model):
    _inherit = 'account.account'

    # Odoo 19 computes this field without making it searchable; the indirect cash
    # flow report filters "other receivables / payables" accounts with it.
    related_taxes_amount = fields.Integer(search='_search_related_taxes_amount')

    @api.model
    def _search_related_taxes_amount(self, operator_, value):
        if operator_ not in _OPS or not isinstance(value, int):
            raise NotImplementedError(f"Unsupported search on related_taxes_amount: {operator_} {value}")
        groups = self.env['account.tax.repartition.line']._read_group(
            [
                ('account_id', '!=', False),
                ('tax_id.company_id', 'in', self.env.company.ids),
            ],
            groupby=['account_id'],
            aggregates=['tax_id:count_distinct'],
        )
        counts = {account.id: count for account, count in groups}
        compare = _OPS[operator_]
        if compare(0, value):
            # Accounts without any tax match too: express it as "not in the others".
            excluded = [aid for aid, count in counts.items() if not compare(count, value)]
            return [('id', 'not in', excluded)]
        return [('id', 'in', [aid for aid, count in counts.items() if compare(count, value)])]
