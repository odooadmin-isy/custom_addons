{
    'name': 'Notify Group Change',
    'version': '19.0.1.0.0',
    'category': 'Tools',
    'summary': 'Email administrators when a user\'s access groups change',
    'description': """
        Send an email notification when a user's assigned groups are changed.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': ['base', 'mail'],
    'data': [
        'data/mail_template.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'AGPL-3',
}
