# -*- coding: utf-8 -*-
##############################################################################
#
# Copyright (c) 2018 brain-tec AG (http://www.braintec-group.com)
# All Right Reserved
#
# See LICENSE file for full licensing details.
#
# Modified for Odoo 19 by ISY (https://www.isyedu.org)
#
##############################################################################
from odoo import api, fields, models

MONTH_TOTAL_FIELDS = (
    ('jul_line_ids', 'jul_total'),
    ('aug_line_ids', 'aug_total'),
    ('sep_line_ids', 'sep_total'),
    ('oct_line_ids', 'oct_total'),
    ('nov_line_ids', 'nov_total'),
    ('dec_line_ids', 'dec_total'),
    ('jan_line_ids', 'jan_total'),
    ('feb_line_ids', 'feb_total'),
    ('mar_line_ids', 'mar_total'),
    ('apr_line_ids', 'apr_total'),
    ('may_line_ids', 'may_total'),
    ('jun_line_ids', 'jun_total'),
)

MONTH_ACTUAL_DEPENDS = tuple(
    '%s.actual_amount' % line_field for line_field, _unused in MONTH_TOTAL_FIELDS
)
MONTH_TOTAL_DEPENDS = tuple(total_field for _unused, total_field in MONTH_TOTAL_FIELDS)


def get_posted_balance(env, account_id, date_from, date_to, company_ids=None, credit_minus_debit=False):
    """Return posted move-line balance for an account in a date range."""
    if not account_id or not date_from or not date_to:
        return 0.0
    domain = [
        ('account_id', '=', account_id),
        ('date', '>=', date_from),
        ('date', '<=', date_to),
        ('parent_state', '=', 'posted'),
    ]
    if company_ids:
        domain.append(('company_id', 'in', list(company_ids)))
    # Budget readers may not have journal-item access. Actuals are a
    # company total, so read the posted lines with the superuser.
    grouped = env['account.move.line'].sudo()._read_group(
        domain,
        aggregates=['debit:sum', 'credit:sum'],
    )
    debit = grouped[0][0] or 0.0 if grouped else 0.0
    credit = grouped[0][1] or 0.0 if grouped else 0.0
    return (credit - debit) if credit_minus_debit else (debit - credit)


class BudgetMonthLineMixin(models.AbstractModel):
    _name = 'budget.month.line.mixin'
    _description = 'Monthly budget actual from posted move lines'
    _inherit = ['mail.thread']

    account_id = fields.Many2one('account.account', string='Account', ondelete='cascade')
    from_date = fields.Date(string='From Date', tracking=True)
    to_date = fields.Date(string='To Date', tracking=True)
    type_id = fields.Selection(related='account_id.account_type', string='Type')
    actual_amount = fields.Float(string='Actual', compute='_compute_actual', tracking=True)

    @api.depends('from_date', 'to_date', 'account_id')
    def _compute_actual(self):
        for rec in self:
            rec.actual_amount = get_posted_balance(
                rec.env,
                rec.account_id.id,
                rec.from_date,
                rec.to_date,
                credit_minus_debit=True,
            )


class BudgetMonthlyReportMixin(models.AbstractModel):
    _name = 'budget.monthly.report.mixin'
    _description = 'Shared monthly opex/capex report totals'
    _inherit = ['mail.thread']

    def _compute_actual(self):
        for rec in self:
            for line_field, total_field in MONTH_TOTAL_FIELDS:
                rec[total_field] = round(sum(rec[line_field].mapped('actual_amount')) / 1000.0)

    def _compute_total(self):
        for rec in self:
            rec.actual_total = sum(rec[total_field] for _unused, total_field in MONTH_TOTAL_FIELDS)
            if rec.budget_total:
                rec.percentage = rec.actual_total / rec.budget_total * 100.0
            else:
                rec.percentage = 0.0
