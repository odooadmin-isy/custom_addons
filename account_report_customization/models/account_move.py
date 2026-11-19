from odoo import models


class AccountMove(models.Model):
    _inherit = "account.move"

    def _get_name_invoice_report(self):
        self.ensure_one()
        move = self.sudo().with_company(self.company_id)
        if move.is_sale_document(include_receipts=True):
            return "account_report_customization.report_invoice_document_isy"
        return super(AccountMove, move)._get_name_invoice_report()

    def js_assign_outstanding_line(self, line_id):
        """Outstanding credits can belong to a child company. Applying them
        reads that company's journal, which the Journal multi-company rule
        otherwise blocks."""
        self.ensure_one()
        line = self.env['account.move.line'].sudo().browse(line_id)
        company_ids = [
            company_id
            for company_id in (
                self.company_id.id,
                line.company_id.id,
                line.move_id.company_id.id,
            )
            if company_id
        ]
        allowed = list(dict.fromkeys(
            company_ids + list(self.env.context.get('allowed_company_ids') or [])
        ))
        return super(
            AccountMove,
            self.sudo().with_context(allowed_company_ids=allowed).with_company(self.company_id),
        ).js_assign_outstanding_line(line_id)
