# -*- coding: utf-8 -*-
from odoo import fields, models


class ResUsersStudioFields(models.Model):
    _inherit = 'res.users'

    x_studio_vendor_pickup = fields.Boolean(string='Vendor Pickup')
