# -*- coding: utf-8 -*-
from odoo import api, fields, models


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    capex_group_id = fields.Many2one('x.capex.group', string='Capex Group')
    workinprocess = fields.Boolean(
        'Work in Process (Capex)',
        related='account_id.workinprocess',
        store=True,
    )


class AccountAccount(models.Model):
    _inherit = 'account.account'

    workinprocess = fields.Boolean('Work in Process (Capex)')


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    capex_group_required = fields.Boolean(
        'Capex required?',
        compute='_compute_capex_group_required',
    )
    capex_group_id = fields.Many2one('x.capex.group', string='Capex Group')

    @api.depends('order_line', 'order_line.product_id')
    def _compute_capex_group_required(self):
        for rec in self:
            workinprocess = False
            for line in rec.order_line:
                product = line.product_id
                account = (
                    product.property_account_expense_id
                    or product.categ_id.property_account_expense_categ_id
                )
                if account.workinprocess:
                    workinprocess = True
                    break
            rec.capex_group_required = workinprocess
