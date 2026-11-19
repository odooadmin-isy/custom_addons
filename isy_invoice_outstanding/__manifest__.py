{
    'name': 'ISY Invoice Outstanding Credits',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': 'Show outstanding credits like Odoo 17: Add, description, amount',
    'description': """
Restore the Odoo 17 outstanding credits layout on customer invoices:
Add button, then the credit description, then the amount.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': ['account'],
    'assets': {
        'web.assets_backend': [
            'isy_invoice_outstanding/static/src/components/account_payment_field/account_payment.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': True,
    'license': 'LGPL-3',
}
