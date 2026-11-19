# -*- coding: utf-8 -*-
from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    portal_inventory_user = fields.Boolean(string='Portal Inventory User', copy=True, default=False)
    portal_inventory_own = fields.Boolean(string="Portal Inventroy ( Own Items )", copy=True, default=False)
    default_location_id = fields.Many2one('stock.location', string="Default Location", domain=[('usage', '=', 'internal')])
