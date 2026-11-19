# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

import logging
_logger = logging.getLogger(__name__)

GENERATOR_LOCATION = [('isy', 'ISY'), ('residence', 'Housing/Residence')]

class Generator(models.Model):
    _name = 'isy.generator'
    _description = 'ISY Generator'

    name = fields.Char(string='Name')
    generator_location = fields.Selection(GENERATOR_LOCATION,
            string='Location', required=True, tracking=True, default='isy')
    active = fields.Boolean(string='Active', default=True)

class GeneratorUsageLogbook(models.Model):
    _name = 'generator.usage.logbook'
    _inherit = ['mail.thread']
    _description = 'Generator Usage Logbook'

    name = fields.Char(string='Name', default='New')
    generator_location = fields.Selection(GENERATOR_LOCATION,
            string='Location', required=True, tracking=True, default='isy')
    date = fields.Date(string='Date', required=True, default=lambda self: fields.Date.today(),
            tracking=True)
    generator_id = fields.Many2one('isy.generator', string='Generator', required=True,
            tracking=True,
            domain="[('generator_location', '=', generator_location)]")
    total_usage = fields.Float(string='Total Usage (Liters)', required=True, tracking=True)
    price_per_liter = fields.Float(string='Price Per Liter (MMK)', required=True, tracking=True)
    total_cost = fields.Float(string='Total Cost', compute='_compute_total_cost',
                        store=True, tracking=True)

    note = fields.Text(string='Note')

    @api.depends('total_usage', 'price_per_liter')
    def _compute_total_cost(self):
        for rec in self:
            rec.total_cost = rec.total_usage * rec.price_per_liter

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('generator.usage.logbook') or 'New'
        return super().create(vals_list)
