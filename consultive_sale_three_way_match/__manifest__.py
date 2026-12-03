{
    'name': 'Sales Three-Way Match Dashboard',
    'version': '19.0.1.0.0',
    'summary': 'Spot order vs delivered vs invoiced quantity mismatches on sales order lines',
    'description': """
Sales Three-Way Match Dashboard
===============================
Compares, for every confirmed sales order line:

* Ordered quantity  vs  Delivered quantity
* Ordered quantity  vs  Invoiced quantity
* Delivered quantity vs Invoiced quantity

and lists every inconsistency on a dashboard (list / pivot / graph) with
filters for date, match / greater than / less than, and an *Ignore* action.
An ignored line comes back automatically if any of its quantities change later.

Works on Odoo 19 Community and Enterprise (depends only on ``sale``).
""",
    'category': 'Sales/Sales',
    'author': 'Consultive',
    'license': 'LGPL-3',
    'depends': ['sale'],
    'data': [
        'security/ir.model.access.csv',
        'security/ir_rules.xml',
        'wizard/sale_match_ignore_wizard_views.xml',
        'report/sale_match_anomaly_views.xml',
        'views/sale_order_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'consultive_sale_three_way_match/static/src/js/open_order_field.js',
            'consultive_sale_three_way_match/static/src/js/open_order_field.xml',
        ],
    },
    'installable': True,
    'application': False,
}
