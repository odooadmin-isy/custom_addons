# -*- coding: utf-8 -*-
{
    'name': 'ISY Journal Sequence',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': 'Per-journal ir.sequence numbering, upgraded from v17 journal_sequence',
    'description': """
Restore journal-level entry sequences (ir.sequence) used in ISY v17.

Journals with Sequence set keep that numbering. Journals without a sequence
use standard Odoo 19 sequence.mixin numbering.

Replaces the paid journal_sequence module without editing paid_addons.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': ['account'],
    'data': [
        'views/account_journal_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
    'auto_install': True,
}
