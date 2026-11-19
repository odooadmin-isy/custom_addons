# -*- coding: utf-8 -*-
from odoo import models, fields


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pos_show_product_price = fields.Boolean(
        related='pos_config_id.show_product_price',
        readonly=False,
    )
    pos_show_closing_cash_count = fields.Boolean(
        related='pos_config_id.show_closing_cash_count',
        readonly=False,
    )
