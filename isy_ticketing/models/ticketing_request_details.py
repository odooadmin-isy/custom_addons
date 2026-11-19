# -*- coding: utf-8 -*-

from odoo import fields, models


class IsyTicketingRequestsDetails(models.Model):
    _name = 'isy.ticketing.requests.details'
    _description = 'ISY Ticketing Request Details'

    name = fields.Char(string="Description")
    qty = fields.Float(string="Qty", default=1)
    details_request_type = fields.Selection(
        [('facility', 'Facility'), ('technology', 'Technology')],
        string="Request Type",
    )
    ticket_id = fields.Many2one('isy.ticketing.requests', string="Ticket No.")
    before_starttime = fields.Selection(
        [('00', '00'), ('15', '15'), ('30', '30'), ('45', '45')],
        string="Before Start Time (Mins)",
        default="00",
    )
