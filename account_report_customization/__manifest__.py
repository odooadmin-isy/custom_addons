{
    'name': 'Accounting Report Customization',
    'version': '19.0.1.0.30',
    'category': 'Accounting/Accounting',
    'summary': 'Customize accounting report formats and styles',
    'description': """
        This module customizes the format and style of accounting reports including:
        - Profit and Loss Report
        - Balance Sheet Report
        - Cash Flow Report

        Features:
        - Custom header and footer
        - Enhanced styling
        - Improved readability
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': ['account', 'account_reports', 'employee_expense_advance', 'isy_purchase'],
    'data': [
        'data/general_ledger.xml',
        'data/pdf_export_template.xml',
        'custom_report/paperformat.xml',
        'views/account_account_views.xml',
        'custom_report/report_invoice_document.xml',
        'custom_report/report_invoice_receipt.xml',
    ],
    'assets': {
        'web.report_assets_common': [
            'account_report_customization/static/src/scss/invoice_report.scss',
        ],
        'account_reports.assets_pdf_export': [
            'account_report_customization/static/src/scss/pdf_export.scss',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
