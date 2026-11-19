# -*- coding: utf-8 -*-

from odoo import fields, models


class IsyTechnicianNeeded(models.Model):
    _name = 'isy.technician.needed'
    _description = 'ISY Technician Needed'

    name = fields.Char(string='Name')
    active = fields.Boolean(default=True)
