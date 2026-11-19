# -*- coding: utf-8 -*-
{
    'name': 'Payroll-Payslip Reporting',
    'version': '19.0.1.0.0',
    'summary': 'Payslip pivot and graph reporting',
    'description': """
Payslip monthly report for HR managers: NET amounts by employee, job,
department, company, and payslip period.
    """,
    'author': 'Cybrosys Techno Solutions',
    'company': 'Cybrosys Techno Solutions',
    'maintainer': 'Cybrosys Techno Solutions',
    'website': 'https://www.cybrosys.com',
    'category': 'Human Resources/Payroll',
    'depends': ['hr_payroll'],
    'license': 'LGPL-3',
    'data': [
        'security/ir.model.access.csv',
        'views/menu_payslip_report.xml',
    ],
    'installable': True,
    'auto_install': False,
}
