# -*- coding: utf-8 -*-
from odoo import fields, models


class AccountAccount(models.Model):
    _inherit = 'account.account'

    savings_for_education = fields.Boolean(string='College Education Saving?')
