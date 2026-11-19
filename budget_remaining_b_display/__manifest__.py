# -*- coding: utf-8 -*-
{
    'name': 'Budget Remaining for C & P',
    'summary': 'Show remaining budget on purchase order lines',
    'description': """
        Display planned, practical, and remaining budget amounts on purchase order lines
        based on the product expense account (operating) or asset account (capital).
    """,
    'author': 'AMS., ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'Accounting',
    'version': '19.0.1.0.0',
    'license': 'LGPL-3',
    'depends': ['purchase'],
    'data': [
        'views/purchase_order_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
