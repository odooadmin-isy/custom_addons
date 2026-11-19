# -*- coding: utf-8 -*-

from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    user_analytic_ids = fields.Many2many(
        'account.analytic.account',
        'analytic_user_rel',
        'user_id',
        'account_analytic_id',
        string='Allowed Cost Centers',
        help='Analytic accounts (cost centers) this user is allowed to see.',
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ['user_analytic_ids']
