# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    card_barcode = fields.Char(string='Card Barcode', tracking=True)
    card_balance = fields.Float(string='Card Balance', readonly=True)

    @api.model
    def _load_pos_data_fields(self, config):
        return super()._load_pos_data_fields(config) + ['card_barcode', 'card_balance']

    def _is_barcode_in_use(self, partner, barcode):
        existing_partner = self.env['res.partner'].sudo().search([('card_barcode', '=', barcode), ('id', '!=', partner.id)])
        return bool(existing_partner)

    def write(self, values):
        if 'card_barcode' in values and values['card_barcode']:
            for rec in self:
                barcode = values['card_barcode']
                if self._is_barcode_in_use(rec, barcode):
                    raise UserError("Barcode already in use.")

        return super().write(values)
