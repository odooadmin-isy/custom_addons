# -*- coding: utf-8 -*-
import time

from odoo import api, fields, models, tools, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_compare, float_is_zero
from odoo.tools.misc import format_date

import logging
_logger = logging.getLogger(__name__)

class ResPartner(models.Model):
    _inherit = "res.partner"

    def _compute_display_name(self):
        special = self.filtered(lambda rec: rec.name and ';' in rec.name and rec.student_number)
        for rec in special:
            lname, fname = rec.name.split(';', 1)
            rec.display_name = fname.lstrip() + ' ' + lname
        remaining = self - special
        if remaining:
            super(ResPartner, remaining)._compute_display_name()

class AccountFiscalYear(models.Model):
    _inherit = "account.fiscal.year"

    active = fields.Boolean(string="Active(?)", default=True)
    ccm_budget = fields.Boolean(string="CCM Budget(?)", default=False)
