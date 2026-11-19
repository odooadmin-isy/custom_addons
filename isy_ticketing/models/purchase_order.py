# -*- coding: utf-8 -*-

from odoo import fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    isy_ticketing_ref = fields.Char(string="ISY Ticketing Ref#", copy=False)
