# -*- coding: utf-8 -*-
{
    'name': 'Employee Restriction on Supervisors',
    'summary': 'Limit which employees a leave supervisor can see',
    'description': """
        Restrict hr.employee records for users in the Leave Supervisor
        Employee Restriction group to the employees listed on their user form.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'Human Resources',
    'version': '19.0.1.0.0',
    'license': 'LGPL-3',
    'depends': ['hr'],
    'data': [
        'security/security.xml',
        'views/users_view.xml',
    ],
    'installable': True,
    'application': False,
}
