# -*- coding: utf-8 -*-
# Part of Probuse Consulting Service Pvt Ltd. See LICENSE file for full copyright and licensing details.

{
    'name': 'Employee Leaves from Web-My Account using Portal User as Employee',
    'version': '19.0.1.0.0',
    'license': 'Other proprietary',
    'category': 'Human Resources',
    'summary': 'Allow portal employees to view and create their own leave requests from My Account',
    'description': """
Allow employees who are portal users to record and manage their own leave
requests from the My Account portal, without a full internal user license.
    """,
    'author': 'Probuse Consulting Service Pvt. Ltd., ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': [
        'website',
        'portal',
        'hr_holidays',
    ],
    'data': [
        'security/holiday_security.xml',
        'security/ir.model.access.csv',
        'views/website_portal_templates.xml',
        'views/users_view.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
