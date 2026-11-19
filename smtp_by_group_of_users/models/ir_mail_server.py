# -*- coding: utf-8 -*-
# Copyright (C) 2018 Jupical Technologies Pvt. Ltd. <http://www.jupical.com>

from odoo import fields, models


class IrMailServer(models.Model):
    _inherit = 'ir.mail_server'

    user_ids = fields.Many2many(
        'res.users',
        'mail_server_users_rel',
        'server_id',
        'user_id',
        string='Users',
        help='Users who should send mail through this outgoing server.',
    )
