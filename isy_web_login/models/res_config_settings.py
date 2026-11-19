# -*- coding: utf-8 -*-

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    isy_login_background = fields.Image(
        related='company_id.isy_login_background',
        readonly=False,
    )
    isy_login_hide_database_manager = fields.Boolean(
        string='Hide database manager link',
        config_parameter='isy_web_login.hide_database_manager',
        default=True,
    )
