# -*- coding: utf-8 -*-

from odoo import fields, models


class MailThread(models.AbstractModel):
    _inherit = 'mail.thread'

    message_follower_ids = fields.One2many(
        groups='base.group_user,base.group_portal',
    )
    message_partner_ids = fields.Many2many(
        groups='base.group_user,base.group_portal',
    )
