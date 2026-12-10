# -*- coding: utf-8 -*-
{
    'name': 'ISY Stock',
    'version': '19.0.1.0.12',
    'summary': 'ISY inventory transfer, stock report, portal, and auditing',
    'description': """
Internal stock transfers, barcode stock report, portal inventory,
stock auditing, and IT inventory reservation APIs for The
International School of Yangon.
    """,
    'category': 'Inventory/Inventory',
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': [
        'stock',
        'hr',
        'mail',
        'portal',
        'product',
        'account_asset',
        'isy_purchase',
        'isy_sync_powerschool_data',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/mail_template_data.xml',
        'views/stock_view.xml',
        'views/stock_menu.xml',
        'views/res_users_views.xml',
        'views/portal_menus.xml',
        'views/inventory_portal_template.xml',
        'views/schedule_return_list_portal_template.xml',
        'views/stock_report_portal_template.xml',
        'views/teacher_stock_report_portal_template.xml',
        'views/portal_my_home_list.xml',
        'report/stock_report.xml',
    ],
    'license': 'LGPL-3',
    'external_dependencies': {
        'python': ['jwt'],
    },
    'assets': {
        'web.assets_frontend': [
            'isy_stock/static/src/css/isy_style.css',
            'isy_stock/static/src/css/portal_home_list.css',
            'isy_stock/static/src/interactions/portal_home_list.js',
        ],
    },
    'installable': True,
    'application': False,
    'pre_init_hook': 'pre_init_hook',
}
