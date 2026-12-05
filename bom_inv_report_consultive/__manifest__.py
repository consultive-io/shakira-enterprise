# -*- coding: utf-8 -*-
{
    'name': 'BoM Component Inventory & Ready to Make Report',
    'version': '19.0.1.0.0',
    'category': 'Inventory/Inventory',
    'summary': 'Warehouse, Category, Finished Product & BoM-wise component inventory with Ready-to-Make calculation and Excel export',
    'description': """
BoM Component Inventory & Ready to Make Report
==============================================

Dedicated report under Inventory -> Reporting:

* Mandatory Date Range (consolidated over range, no date-wise breakdown rows)
* Multi-select Category, Product, or BoM filters (auto-loops BoMs for matched products)
* Warehouse scoping: empty = All Warehouses Consolidated; selected = separate per warehouse
* Company-wise isolation
* Hierarchy: Warehouse -> Category -> Finished Product -> BoM -> Component
* Multiple BoMs per Finished Product displayed separately with individual Ready to Make qty
* Finished Good / BoM rows display Ready to Make (based on live component On-Hand Qty)
* Component rows display Received Qty (Purchase - Return), Opening Qty, Production Qty, Damage Qty + Repair Use, Closing Qty & Live On Hand Qty
* Clickable BoM links & Stock Move drilldowns, collapsible UI and native grouped Excel export
""",
    'author': 'Consultive',
    'license': 'LGPL-3',
    'depends': ['mrp', 'stock', 'repair'],
    'data': [
        'security/ir.model.access.csv',
        'security/bom_inv_security.xml',
        'wizard/bom_inv_wizard_views.xml',
        'views/menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'bom_inv_report_consultive/static/src/dashboard/bom_inv_dashboard.scss',
            'bom_inv_report_consultive/static/src/dashboard/bom_inv_dashboard.js',
            'bom_inv_report_consultive/static/src/dashboard/bom_inv_dashboard.xml',
        ],
    },
    'external_dependencies': {'python': ['xlsxwriter']},
    'installable': True,
    'application': False,
}
