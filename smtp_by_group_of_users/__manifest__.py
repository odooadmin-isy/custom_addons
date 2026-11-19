# -*- coding: utf-8 -*-
# Copyright (C) 2018 Jupical Technologies Pvt. Ltd. <http://www.jupical.com>
{
    'name': 'SMTP By Group Of Users',
    'summary': 'Configure a different outgoing mail server for a group of users',
    'version': '19.0.1.0.0',
    'category': 'Mail',
    'author': 'Jupical Technologies Pvt. Ltd., ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'license': 'LGPL-3',
    'depends': ['mail'],
    'data': [
        'views/ir_mail_server_view.xml',
    ],
    'images': [
        'static/description/poster_image.png',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
