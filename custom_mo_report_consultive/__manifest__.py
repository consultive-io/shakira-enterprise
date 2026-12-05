# -*- coding: utf-8 -*-
{
    'name': 'Manufacturing Production Report',
    'version': '19.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Warehouse, Category & Product-wise Production & Delivery summary with collapsible date-wise drilldown and Excel export',
    'description': """
Manufacturing Production Report
===============================

Dedicated report under Manufacturing -> Reporting (separate from Inventory):

* Mandatory Date Range (preset or custom)
* Single / Multiple Product selection, or Single / Multiple Category search
* Single / Multiple / All Warehouse scoping, strictly isolated by active company
* Hierarchy: Warehouse -> Category -> Product -> Collapsible Dates
* Actual Opening, Net Production (Production - Unbuild), Net Delivery (Sales Delivery - Return), Actual Closing
* Clickable date-wise Production & Delivery drilldown links and native Excel export
""",
    'author': 'Consultive',
    'license': 'LGPL-3',
    'depends': ['mrp', 'stock'],
    'data': [
        'security/ir.model.access.csv',
        'security/mo_report_security.xml',
        'wizard/mo_report_wizard_views.xml',
        'views/menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'custom_mo_report_consultive/static/src/dashboard/mo_dashboard.scss',
            'custom_mo_report_consultive/static/src/dashboard/mo_dashboard.js',
            'custom_mo_report_consultive/static/src/dashboard/mo_dashboard.xml',
        ],
    },
    'external_dependencies': {'python': ['xlsxwriter']},
    'installable': True,
    'application': False,
}
