# -*- coding: utf-8 -*-

from odoo import fields, models


class FleetReservedTime(models.Model):
    _name = 'fleet.reserved'
    _description = 'Reserved Time'

    user = fields.Many2one('res.users', string='Users')
    date_from = fields.Datetime(string='Reserved Date From')
    date_to = fields.Datetime(string='Reserved Date To')
    reserved_obj = fields.Many2one('fleet.vehicle')

class DriverAllocateTime(models.Model):
    _name = 'driver.allocation'
    _description = 'Driver Allocation'

    user = fields.Many2one('res.users', string='Users')
    date_from = fields.Datetime(string='Reserved Date From')
    date_to = fields.Datetime(string='Reserved Date To')
    ticket_id = fields.Many2one('isy.ticketing.requests')

class FleetVehicleInherit(models.Model):
    _inherit = 'fleet.vehicle'

    check_availability = fields.Boolean(default=True, copy=False)
    reserved_time = fields.One2many(
        'fleet.reserved',
        'reserved_obj',
        string='Reserved Time',
    )
