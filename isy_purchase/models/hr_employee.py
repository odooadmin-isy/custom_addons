# -*- coding: utf-8 -*-
from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    x_studio_vendor_pickup = fields.Boolean(string='To Pay')
