# -*- coding: utf-8 -*-
{
    'name': 'Capex Opex Report',
    'summary': 'Monthly opex report from budget lines, with capex group mapping.',
    'version': '19.0.1.0.2',
    'description': """
        Generate monthly opex reports from budget-extension accounts and
        compare budget versus posted actuals. Capex groups can be set on
        journal items, accounts, and purchase orders.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'Accounting/Accounting',
    'depends': [
        'account',
        'purchase',
        'accounting_budget_extension_V7',
    ],
    'license': 'LGPL-3',
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/data.xml',
        'views/opex_view.xml',
        'views/opex_report.xml',
        'views/x_opex_view.xml',
        'views/x_capex_view.xml',
        'views/account_move_view.xml',
        'wizard/opex_opening_view.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
