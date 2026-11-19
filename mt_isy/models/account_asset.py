# -*- coding: utf-8 -*-
from odoo import fields, models


class AccountAsset(models.Model):
    _inherit = 'account.asset'
    _order = 'acquisition_date desc'

    posted_count = fields.Integer(string='Posted Count', compute='_compute_posted_count')

    def _compute_posted_count(self):
        for rec in self:
            rec.posted_count = len(rec.depreciation_move_ids.filtered(lambda move: move.state == 'posted'))


class AccountAccount(models.Model):
    _inherit = 'account.account'

    extra_group_id = fields.Many2many('account.group.extra', string='Extra Account')
    savings_for_education = fields.Boolean(string='College Education Saving?')
    no_budget = fields.Boolean(string='No Budget', default=False)
    x_studio_account_type = fields.Selection(related='account_type', string='Account Type')


class AccountGroupExtra(models.Model):
    _name = 'account.group.extra'
    _description = 'Extra Account Group'

    name = fields.Char(string='Name')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
