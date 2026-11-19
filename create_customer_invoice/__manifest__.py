{
    'name': 'Create Customer Invoice',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Accounting',
    'sequence': 20,
    'summary': 'Create customer invoices for one or more partners',
    'description': """
        Create customer invoices for an individual customer or multiple customers
        from the contact list.
    """,
    'author': 'Synconics Technologies Pvt. Ltd., ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': ['account'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/customer_invoice_view.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
