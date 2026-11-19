# Copyright 2016 Vividlab (<http://www.vividlab.de>)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    'name': 'Web Timepicker Widget',
    'version': '19.0.1.0.0',
    'author': 'VividLab, Kaushal Prajapati, Alexandre Díaz, Odoo Community Association (OCA), ISY',
    'company': 'The International School Yangon',
    'license': 'AGPL-3',
    'category': 'Web',
    'website': 'https://www.isyedu.org',
    'summary': 'Timepicker widget for float fields displayed as HH:mm',
    'depends': ['web'],
    'assets': {
        'web.assets_backend': [
            'web_widget_timepicker/static/src/js/web_widget_timepicker.js',
            'web_widget_timepicker/static/src/xml/web_widget_timepicker.xml',
            'web_widget_timepicker/static/src/scss/web_widget_timepicker.scss',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
}
