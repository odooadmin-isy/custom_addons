# -*- coding: utf-8 -*-

from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    user_employee_ids = fields.Many2many(
        'hr.employee',
        'employee_user_rel',
        'user_id',
        'employee_id',
        string='Employee for Leave',
        help='Employees this leave supervisor is allowed to see.',
    )
