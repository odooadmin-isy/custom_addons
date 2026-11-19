# -*- coding: utf-8 -*-
from odoo import fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    portal_payslip_process_request_user = fields.Boolean(string="Portal Payroll Process Requestor", copy=True, default=False)


class ResCompany(models.Model):
    _inherit = 'res.company'

    # Also declared in save_edit_auto_restrict, which loads before the
    # sale company views are validated on -u all.
    short_name = fields.Char(string='Short Name')
