# -*- coding: utf-8 -*-
{
    'name': 'ISY Row Number in List View',
    'version': '19.0.1.0.0',
    'summary': 'Display row numbers in list views without remounting the list renderer',
    'category': 'Web',
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'license': 'LGPL-3',
    'depends': ['web'],
    'assets': {
        'web.assets_backend': [
            'isy_rowno_in_tree/static/src/xml/list_render.xml',
            'isy_rowno_in_tree/static/src/css/rowno.css',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
