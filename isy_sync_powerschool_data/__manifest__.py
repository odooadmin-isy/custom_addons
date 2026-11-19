# -*- coding: utf-8 -*-
{
    'name': 'Synchronize PowerSchool Data',
    'category': 'Tools',
    'summary': 'Synchronize partner and employee data from PowerSchool',
    'version': '19.0.1.0.2',
    'description': """
        Synchronize student, guardian, and employee data from PowerSchool.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': ['account', 'contacts', 'hr'],
    'data': [
        'data/cron_data.xml',
        'views/res_partner_views.xml',
        'views/employee.xml',
    ],
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'pre_init_hook': 'pre_init_hook',
}
