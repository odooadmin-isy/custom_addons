# -*- coding: utf-8 -*-
{
    'name': 'Analytic Restriction on Users',
    'version': '19.0.1.0.0',
    'summary': 'Limit analytic accounts (cost centers) a user can see',
    'description': """
Restrict account.analytic.account records for users in the Analytic
Account Restriction group to the cost centers listed on their user form.
    """,
    'category': 'Accounting',
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'license': 'LGPL-3',
    'depends': ['analytic'],
    'data': [
        'security/security.xml',
        'views/res_users_views.xml',
    ],
    'installable': True,
    'application': False,
}
