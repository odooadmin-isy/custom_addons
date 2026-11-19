# -*- coding: utf-8 -*-

from odoo import fields, models

from .constants import KEY_SELECTION_TYPE


class DiscussChannel(models.Model):
    _inherit = 'discuss.channel'

    key_type = fields.Selection(
        KEY_SELECTION_TYPE,
        string='Master Requests Type',
        help='hidden field to control menu level',
    )
