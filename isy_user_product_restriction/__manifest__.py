# -*- coding: utf-8 -*-
{
    'name': 'ISY User Product Restriction',
    'version': '19.0.0.0.1',
    'summary': 'Odoo 19-safe product restrictions for users and POS',
    'description': """
Keep Allowed Products on the user form, but do not apply
those filters to Administrators.
    """,
    'category': 'Inventory',
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'license': 'LGPL-3',
    'depends': [
        'product'
    ],
    'data': [
        'security/security.xml',
        'security/ir_rules.xml',
        'views/user_view.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
