{
    'name': 'Save Edit Auto Restrict',
    'version': '19.0.1.0.3',
    'category': 'Web',
    'summary': 'Restrict auto-save and customize save/discard buttons',
    'description': """
        Restrict form autosave on leave, tab hide, and tab close.
        Prompt to save or discard dirty changes, and label the
        form Save / Discard buttons.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'depends': ['web'],
    'assets': {
        'web.assets_backend': [
            'save_edit_auto_restrict/static/src/css/button.css',
            'save_edit_auto_restrict/static/src/views/form/form_controller.js',
            'save_edit_auto_restrict/static/src/views/form/form_status_indicator.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
