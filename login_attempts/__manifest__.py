# -*- coding: utf-8 -*-
{
    'name': 'SW - Login Attempts Log',
    'summary': 'View and keep all login trials for all user accounts.',
    'license': 'Other proprietary',
    'author': 'Smart Way Business Solutions, ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'Extra Tools',
    'version': '19.0.1.0.0',
    'depends': ['base', 'mail', 'base_setup'],
    'data': [
        'data/update_user_status.xml',
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        'views/login_user_views.xml',
        'views/res_users.xml',
        'views/res_config_view.xml',
    ],
    'images': [
        'static/description/image.png',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
