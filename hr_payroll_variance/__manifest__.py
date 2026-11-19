{
    'name': 'HR Payroll Variance Report',
    'version': '19.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Track last month salary and variance on payslip lines',
    'description': """
        Adds previous-month NET salary and variance fields on payslip lines,
        and a pivot/list report under Payroll Reporting.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': ['hr_payroll'],
    'data': [
        'views/hr_payslip_line_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
    'auto_install': False,
}
