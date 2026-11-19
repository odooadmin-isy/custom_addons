# -*- coding: utf-8 -*-
{
    'name': 'ISY Budget Available Amount',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': 'Show available budget amount after reserved commitments',
    'description': """
Display available budget amount per account for the current fiscal year,
considering remaining balance and reserved amounts from purchase orders,
employee advances, reimbursements, and draft journal entries.

Upgraded from ISY v17 isy_budget_available_amount.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': [
        'account',
        'purchase',
        'accounting_budget_extension_V7',
        'mt_isy',
        'employee_expense_advance',
    ],
    'license': 'LGPL-3',
    'data': [
        'security/ir.model.access.csv',
        'views/budget_available_amount_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
