{
    'name': 'Indirect Cash Flow Statement',
    'version': '19.0.1.0.0',
    'author': 'Consultive',
    'category': 'Accounting/Accounting',
    'summary': 'Indirect method Cash Flow Statement (backport of the Odoo 20 report)',
    'depends': ['account_reports'],
    'data': [
        'data/account_tags.xml',
        'data/cash_flow_indirect_report.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'OEEL-1',
}
