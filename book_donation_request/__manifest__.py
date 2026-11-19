# -*- coding: utf-8 -*-
{
    'name': 'Book Donation Request',
    'summary': 'Librarian book donation list requests with two-step approval',
    'description': """
        Librarians submit lists of proposed book donations.
        Each request goes through first and second approval before it is accepted.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'ISY Modules',
    'version': '19.0.1.0.1',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'hr', 'isy_ticketing', 'isy_stock'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/mail_template/book_donation_request.xml',
        'views/book_donation_request_views.xml',
        'views/res_config_settings_views.xml',
        'views/ticketing_config_views.xml',
        'views/menus.xml',
    ],
    'installable': True,
    'application': True,
}
