# -*- coding: utf-8 -*-

from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.translate import _


class IsyResourcesLocationsReserved(models.Model):
    _name = 'isy.resources.locations.reserved'
    _description = 'Reserved Time Resources'
    _rec_name = 'reserved_obj'

    user = fields.Many2one('res.users', string='Users')
    date_from = fields.Datetime(string='From Inactive')
    date_to = fields.Datetime(string='To Inactive')
    date_from_toshow = fields.Datetime(string='Reserved Date From', compute='_compute_date', store=True)
    date_to_toshow = fields.Datetime(string='Reserved Date To', compute='_compute_date', store=True)
    reserved_obj = fields.Many2one('stock.location', string='Locations')
    request_id = fields.Many2one('isy.ticketing.requests')

    @api.depends('date_from', 'date_to')
    def _compute_date(self):
        for rec in self:
            rec.date_from_toshow = rec.date_from - timedelta(hours=6, minutes=30) if rec.date_from else False
            rec.date_to_toshow = rec.date_to - timedelta(hours=6, minutes=30) if rec.date_to else False


class StockLocation(models.Model):
    _inherit = 'stock.location'

    reserved_time = fields.One2many(
        'isy.resources.locations.reserved',
        'reserved_obj',
        string='Reserved Time',
        readonly=True,
    )


class IsyResourcesLocations(models.Model):
    _name = 'isy.resources.locations'
    _description = 'ISY Resource Locations'
    _inherit = ['mail.thread']

    name = fields.Char()
    is_location = fields.Boolean(string='Location(?)')
    address = fields.Text(string='Address')
    building_id = fields.Many2one('isy.building', string="Building")
    isy_parent_resource_id = fields.Many2one(
        'isy.resources.locations',
        'Parent Resources',
        index=True,
        ondelete='cascade',
        help="This is the parent resource where current resources comes from.",
    )
    active = fields.Boolean(default=True)

    def _validate_isy_parent_building(self, isy_parent_resource_id, building_id):
        if isy_parent_resource_id and building_id:
            parent_building_id = self.browse(isy_parent_resource_id).building_id.id
            if parent_building_id != building_id:
                raise UserError(_("Current Building and Parent Resources's Building must same!"))

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            self._validate_isy_parent_building(values.get('isy_parent_resource_id'), values.get('building_id'))
        return super().create(vals_list)

    def write(self, values):
        self._validate_isy_parent_building(values.get('isy_parent_resource_id'), values.get('building_id'))
        return super().write(values)
