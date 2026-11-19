# -*- coding: utf-8 -*-
{
    'name': 'ISY Employee',
    'version': '19.0.1.0.5',
    'summary': 'ISY employee master data, income statement, and employment letters',
    'description': """
Employee form fields, yearly income statements, new-year income tax
comparison, and employment verification letters for The International School Yangon.
    """,
    'category': 'Human Resources/Employees',
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': [
        'hr',
        'hr_payroll',
        'hr_work_entry_enterprise',
        'mail',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/employment_letter_paperformat.xml',
        'views/hr_employee_company_views.xml',
        'views/studio_employee_views.xml',
        'views/employee_income_statement_views.xml',
        'wizard/employee_income_statement_wizard_views.xml',
        'views/employee_new_year_income_tax_views.xml',
        'report/employee_income_statement_report.xml',
        'report/employee_report_local_bm.xml',
        'report/employee_report_local_d.xml',
        'report/employee_report_exp_bm.xml',
        'report/employee_report_exp_d.xml',
        'report/resigned_employee_report_exp_bm.xml',
        'report/resigned_employee_report_exp_d.xml',
        'report/resigned_employee_report_loc_bm.xml',
        'report/resigned_employee_report_loc_d.xml',
    ],
    'assets': {
        'web.report_assets_common': [
            'isy_employee/static/src/scss/isy_font.scss',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
    'pre_init_hook': 'pre_init_hook',
    'post_init_hook': 'post_init_hook',
}
