# -*- coding: utf-8 -*-

from odoo import fields, models


class IsyTicketingConfig(models.Model):
    _inherit = 'isy.ticketing.config'

    book_donation_url = fields.Char(
        string='Book Donation Request',
        default='https://sas.isyedu.org/web#id={id}&model=book.donation.request&view_type=form',
        help='Use {id} as the request id placeholder.',
    )

    def _url_template_for(self, record):
        if record._name == 'book.donation.request':
            return self.book_donation_url
        return super()._url_template_for(record)
