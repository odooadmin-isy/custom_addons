# -*- coding: utf-8 -*-
{
    'name': 'ISY Login',
    'summary': 'Branded login page for The International School Yangon',
    'description': """
        Replaces the standard Odoo login page with an ISY-branded screen.
        Configure the full-page background image and database-manager link
        under Settings → ISY Login.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'Website',
    'version': '19.0.1.0.4',
    'license': 'LGPL-3',
    'depends': ['web', 'website', 'auth_oauth', 'auth_signup'],
    'data': [
        'data/auth_oauth_provider.xml',
        'views/login_templates.xml',
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'isy_web_login/static/src/css/isy_login.css',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': True,
}
