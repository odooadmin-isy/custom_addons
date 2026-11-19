# -*- coding: utf-8 -*-
# Part of AktivSoftware See LICENSE file for full copyright
# and licensing details.
{
    'name': 'User Activity Log',
    'summary': 'Show recent activity of users',
    'description': """
        Track records a user opened and the field values present when they saved.
        Users can open their own recent logs from the user menu.
    """,
    'author': 'Aktiv Software, ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'Extra Tools',
    'version': '19.0.1.0.0',
    'license': 'AGPL-3',
    'depends': ['web'],
    'data': [
        'security/ir.model.access.csv',
        'security/user_log_security.xml',
        'views/user_activity_view.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'user_recent_log/static/src/js/form_controller_patch.js',
            'user_recent_log/static/src/js/user_menu_items.js',
        ],
    },
    'installable': True,
    'application': True,
}
