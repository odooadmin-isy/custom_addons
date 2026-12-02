# -*- coding: utf-8 -*-
{
    'name': 'ISY HR Leave',
    'version': '19.0.1.0.9',
    'summary': 'ISY time-off request, approval, and leave-type customizations',
    'description': """
Leave request form, sub leave types, accumulated leave checks, and
leave-type ordering for The International School Yangon.
    """,
    'category': 'Human Resources/Time Off',
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': [
        'hr',
        'hr_holidays',
        'hr_employee_leave_acc',
        'mail',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'views/hr_sub_leave_type_views.xml',
        'views/hr_leave_views.xml',
        'views/hr_leave_type_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'isy_hr_leave/static/src/leave_stats/leave_stats.js',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
    'pre_init_hook': 'pre_init_hook',
    'post_init_hook': 'post_init_hook',
}
