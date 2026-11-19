from odoo import models


class AccountMove(models.Model):
    _inherit = "account.move"

    def _compute_payments_widget_to_reconcile_info(self):
        super()._compute_payments_widget_to_reconcile_info()
        for move in self:
            widget = move.invoice_outstanding_credits_debits_widget
            if not widget or not widget.get('content'):
                continue
            for item in widget['content']:
                line = self.env['account.move.line'].browse(item.get('id'))
                credit_move = line.move_id
                item['journal_name'] = (
                    credit_move.ref
                    or line.ref
                    or credit_move.payment_reference
                    or credit_move.name
                )
            move.invoice_outstanding_credits_debits_widget = widget
