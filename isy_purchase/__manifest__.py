# -*- coding: utf-8 -*-
{
    'name': 'ISY Purchase',
    'version': '19.0.1.0.3',
    'summary': 'ISY purchase order approval, budget checks, and audit report',
    'description': """
Purchase order multi-step check/approval, capital-asset and attachment
fields, budget warnings, and the PO audit PDF for The International
School of Yangon.
    """,
    'category': 'Inventory/Purchase',
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': [
        'purchase',
        'purchase_stock',
        'hr',
        'mail',
        'account',
        'capex_opex_report',
    ],
    'data': [
        'security/security.xml',
        'views/purchase_view.xml',
        'views/hr_employee_views.xml',
        'views/purchase_menu.xml',
        'data/mail_template_data.xml',
        'report/purchase_report.xml',
    ],
    'license': 'LGPL-3',
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
}
