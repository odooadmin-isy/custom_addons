# -*- coding: utf-8 -*-
from odoo import api, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _budget_touch_practical(self):
        accounts = self.line_ids.account_id
        if not accounts:
            return
        budgets = self.env['budgetextension.budget'].sudo().search([
            ('account_id', 'in', accounts.ids),
        ])
        budgets._mark_practical_to_recompute()

    def _post(self, soft=True):
        posted = super()._post(soft=soft)
        posted._budget_touch_practical()
        return posted

    def button_draft(self):
        accounts = self.line_ids.account_id
        res = super().button_draft()
        self.env['budgetextension.budget'].sudo().search([
            ('account_id', 'in', accounts.ids),
        ])._mark_practical_to_recompute()
        return res

    def button_cancel(self):
        accounts = self.line_ids.account_id
        res = super().button_cancel()
        self.env['budgetextension.budget'].sudo().search([
            ('account_id', 'in', accounts.ids),
        ])._mark_practical_to_recompute()
        return res

    def write(self, vals):
        res = super().write(vals)
        if {'date', 'invoice_date'} & set(vals):
            self._budget_touch_practical()
        return res


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    def _budget_touch_accounts(self, accounts):
        accounts = accounts.exists()
        if not accounts:
            return
        self.env['budgetextension.budget'].sudo().search([
            ('account_id', 'in', accounts.ids),
        ])._mark_practical_to_recompute()

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        posted = lines.filtered(lambda line: line.parent_state == 'posted')
        posted._budget_touch_accounts(posted.account_id)
        return lines

    def write(self, vals):
        tracked = {'account_id', 'debit', 'credit', 'balance', 'date', 'company_id'} & set(vals)
        previous_accounts = self.env['account.account']
        if tracked:
            previous_accounts = self.filtered(
                lambda line: line.parent_state == 'posted'
            ).account_id
        res = super().write(vals)
        if tracked:
            posted = self.filtered(lambda line: line.parent_state == 'posted')
            posted._budget_touch_accounts(previous_accounts | posted.account_id)
        return res

    def unlink(self):
        posted = self.filtered(lambda line: line.parent_state == 'posted')
        accounts = posted.account_id
        res = super().unlink()
        self.env['account.move.line']._budget_touch_accounts(accounts)
        return res
