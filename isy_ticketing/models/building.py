# -*- coding: utf-8 -*-

from odoo import fields, models


class IsyBuildings(models.Model):
    _name = 'isy.building'
    _description = 'ISY Building'
    _inherit = ['mail.thread']

    name = fields.Char(string="Building Name")
    isy_address = fields.Text(string="Address")
    isy_phone = fields.Char(string="Phone")
    isy_type = fields.Char(string="Type")
    isy_year_built = fields.Char(string="Year Built")
    isy_area = fields.Char(string="Area (Sq ft)")
    isy_no_of_units = fields.Char(string="Number of units")
    isy_emergency_info = fields.Text(string="Emergency Info")
    isy_additional_comments = fields.Text(string="Additional Comments")
    active = fields.Boolean(string="Active(?)", default=True)
