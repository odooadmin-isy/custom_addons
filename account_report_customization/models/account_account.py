# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.tools import SQL


class AccountAccount(models.Model):
    _inherit = 'account.account'

    # v19 core computes group_id from the code prefix and does not store it.
    # Field overrides keep the parent compute unless it is cleared. These
    # groups are chosen on the account and have no prefix, so the compute
    # shows a blank Group. Keep the value that was stored on the account.
    group_id = fields.Many2one(
        'account.group',
        string='Group',
        compute=None,
        store=True,
        readonly=False,
        index=True,
        help='Reporting group for this account.',
    )

    def _isy_code_companies(self):
        """Companies whose account codes must be visible together.

        ``code`` is stored on the company root. A multi-company report still
        reads it with only the first selected company, so the other companies'
        accounts never match a code formula and never appear on the lines.
        """
        companies = self.env.companies or self.env.company
        ordered = self.env.company | (companies - self.env.company)
        keys = self.env['res.company']
        seen = set()
        for company in ordered:
            for candidate in (company.root_id, company):
                if candidate.id and candidate.id not in seen:
                    seen.add(candidate.id)
                    keys |= candidate
        return keys

    def _field_to_sql(self, alias, field_expr, query=None):
        companies = self._isy_code_companies()
        if field_expr == 'code' and len(companies) > 1:
            column = SQL.identifier(alias, 'code_store', to_flush=self._fields['code_store'])
            parts = [SQL("NULLIF(%s->>%s, '')", column, str(company.id)) for company in companies]
            return SQL("COALESCE(%s)", SQL(", ").join(parts))
        return super()._field_to_sql(alias, field_expr, query)

    def _search_code(self, operator, value):
        companies = self._isy_code_companies()
        if (
            len(companies) <= 1
            or not value
            or operator not in ('=', '=like', '=ilike', 'like', 'ilike', 'in')
        ):
            return super()._search_code(operator, value)

        account_model = self.with_context(active_test=False).sudo()
        ids = []
        seen = set()
        for company in companies:
            matched_ids = account_model.with_company(company)._search([
                ('code_store', operator, value),
            ]).get_result_ids()
            for account_id in matched_ids:
                if account_id not in seen:
                    seen.add(account_id)
                    ids.append(account_id)
        return [('id', 'in', ids)]

    @api.depends_context('company', 'formatted_display_name')
    @api.depends('code', 'code_store', 'company_ids')
    def _compute_display_name(self):
        super()._compute_display_name()
        if len(self.env.companies) <= 1 or not self.env.user.has_group('account.group_account_readonly'):
            return
        for account in self.filtered(lambda account: not account.code):
            code = False
            for company in self._isy_code_companies():
                code = account.with_company(company).sudo().code_store
                if code:
                    break
            if code:
                account.display_name = f"{code} {account.name}"
