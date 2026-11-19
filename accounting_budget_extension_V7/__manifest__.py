# -*- coding: utf-8 -*-
##############################################################################
#
# Copyright (c) 2018 brain-tec AG (http://www.braintec-group.com)
# All Right Reserved
#
# See LICENSE file for full licensing details.
#
# Modified for Odoo 19 by ISY (https://www.isyedu.org)
# Modifications Copyright (c) 2026 The International School Yangon
#
##############################################################################
{
    'name': 'Budget Extension',
    'summary': 'Create budgets easily. Compare budgets in a financial report.',
    'description': """
        Budget Extension module for extending reports:
            - Add new, extended budgets to an account for a fiscal year
              and show their information in a financial report.
            - Compare the budgets grouped by account and sorted by the end date.
            - Let the system calculate the recommended period length for the budget.
    """,
    'author': 'brain-tec, ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'Accounting/Accounting',
    'version': '19.0.1.0.5',
    'license': 'OPL-1',
    'depends': [
        'accountant',
        'hr',
        'mail',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/budget.xml',
        'data/paper_format.xml',
        'views/budget.xml',
        'views/opex_view.xml',
        'views/capex_view.xml',
        'views/budget_templates.xml',
        'views/opex_capex_config.xml',
        'wizards/opex.xml',
        'wizards/capex.xml',
        'reports/report.xml',
        'reports/opex_report.xml',
        'reports/capex_report.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'pre_init_hook': 'pre_init_hook',
    'post_init_hook': 'post_init_hook',
}
