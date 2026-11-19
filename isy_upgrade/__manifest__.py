# -*- coding: utf-8 -*-
{
    'name': 'ISY Upgrade Compatibility',
    'version': '19.0.1.0.16',
    'category': 'Hidden',
    'summary': 'v17 leftover data fixes for the Odoo 19 upgrade',
    'description': """
Database-side compatibility for upgrading ISY from Odoo 17 to 19.

Does not patch third-party addons. Extra pre-migrate scripts live in
upgrade/ and are loaded through the Odoo upgrade_path config key.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': ['base'],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
    'auto_install': False,
    'post_init_hook': 'post_init_hook',
}
