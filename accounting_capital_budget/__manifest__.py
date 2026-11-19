# -*- coding: utf-8 -*-
{
    'name': 'Capital Budget',
    'summary': 'Create capital budgets and compare planned vs actual amounts',
    'description': """
        Create capital budgets for an account and fiscal year:
            - Record planned amounts by account and period.
            - Compare planned vs actual amounts.
            - Let the system calculate the recommended period length for the budget.
    """,
    'author': 'Aye Myat Say, ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'Accounting/Accounting',
    'version': '19.0.1.0.0',
    'license': 'OPL-1',
    'depends': [
        'account_reports',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/budget.xml',
        'data/budget.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
