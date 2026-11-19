# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

import logging
_logger = logging.getLogger(__name__)

class VehicleGeneratorLogbook(models.Model):
    _name = 'vehicle.generator.logbook'
    _inherit = ['mail.thread']
    _description = 'Vehicle/Generator Fuel Logbook'

    def _get_vehicle_selection(self):
        vehicles = self.env['fleet.vehicle'].sudo().search([])
        return [(str(v.id), v.name) for v in vehicles]

    name = fields.Char(string='Name', default='New')
    logbook_type = fields.Selection([('vehicle', 'Vehicle'), ('generator', 'Generator')],
                    string='Type', required=True, default='vehicle', tracking=True)
    fuel_type = fields.Selection([('gasoline', 'Gasoline'), ('diesel', 'Diesel')],
            string='Fuel Type', tracking=True)
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', tracking=True,
            domain="[('check_availability', '=', True)]")
    vehicle_selection = fields.Selection(
                            selection='_get_vehicle_selection',
                            string='Vehicle',
                        )
    driver_id = fields.Many2one('res.users', string='Driver', tracking=True,
            domain="[('portal_transportation_request_driver', '=', True)]")
    date = fields.Date(string='Date', required=True, default=lambda self: fields.Date.today(),
            tracking=True)
    current_mileage = fields.Float(string='Current Mileage', tracking=True)

    amount_purchased = fields.Float(string='Amount Purchased (Liter)', tracking=True)
    price_per_liter = fields.Float(string='Price Per Liter', tracking=True)
    total_price = fields.Float(string='Total Price', compute='_compute_total_price',
                        store=True, tracking=True)

    note = fields.Text(string='Note')

    @api.onchange('vehicle_selection')
    def _onchange_vehicle_selection(self):
        if self.vehicle_selection:
            self.vehicle_id = int(self.vehicle_selection)

    @api.depends('amount_purchased', 'price_per_liter')
    def _compute_total_price(self):
        for rec in self:
            rec.total_price = rec.amount_purchased * rec.price_per_liter

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('vehicle.generator.logbook') or 'New'
        return super().create(vals_list)
