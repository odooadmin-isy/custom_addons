# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .constants import KEY_SELECTION_TYPE


class IsyRequestType(models.Model):
    _name = 'isy.request.type'
    _description = 'ISY Request Type'

    name = fields.Char(string='Request Type')
    key_type = fields.Selection(
        KEY_SELECTION_TYPE,
        string='Master Requests Type',
        help='hidden field to control menu level',
    )
    is_request = fields.Boolean(
        string='Enable Request Field(?)',
        help='This will show request field in requestes form',
    )
    active = fields.Boolean(default=True)
    default_request = fields.Boolean(default=False)

    @api.constrains('default_request')
    def _check_something(self):
        for record in self:
            if record.key_type not in ['maintenance', 'technology'] and record.default_request:
                raise ValidationError(
                    "Allow to check True only for maintenance request and technology request"
                )
            count_check = record.search([('default_request', '=', True), ('key_type', '=', 'maintenance')])
            if not count_check:
                count_check = record.search([('default_request', '=', True), ('key_type', '=', 'technology')])
            if len(count_check) > 1:
                raise ValidationError(
                    "Please disable the old one first.Only allow for one key type per one default_request"
                )
