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
from datetime import date, datetime, timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT

from .month_line_mixin import get_posted_balance

# Before FY 2021-22 close, NPT (company 4) actuals were posted on company 1.
_HISTORICAL_FY_CUTOFF = date(2022, 6, 30)
_LEGACY_COMPANY_ID = 1
_NPT_COMPANY_ID = 4


class Budget(models.Model):
    _name = 'budgetextension.budget'
    _description = 'Account Budget for a fiscal year'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'end_date desc, account_type_order asc'

    @api.model
    def _company_fiscalyear_date(self, year):
        company = self.env.company
        return datetime.strptime(
            '%04d-%02d-%02d' % (
                int(year),
                int(company.fiscalyear_last_month),
                int(company.fiscalyear_last_day),
            ),
            DEFAULT_SERVER_DATE_FORMAT,
        )

    @api.model
    def _default_start_date(self):
        now = datetime.now()
        year = now.year + 1 if self.env.context.get('future_fiscal_year') else now.year
        e_fiscal_date = self._company_fiscalyear_date(now.year)
        if now < e_fiscal_date:
            temp = self._company_fiscalyear_date(year - 1)
        else:
            temp = self._company_fiscalyear_date(year)
        return (temp + timedelta(days=1)).date()

    @api.model
    def _default_end_date(self):
        now = datetime.now()
        year = now.year + 1 if self.env.context.get('future_fiscal_year') else now.year
        e_fiscal_date = self._company_fiscalyear_date(now.year)
        if now < e_fiscal_date:
            temp = self._company_fiscalyear_date(year)
        else:
            temp = self._company_fiscalyear_date(year + 1)
        return temp.date()

    name = fields.Char(
        string='Budget Name',
        required=True,
        help='Required to distinguish the budgets',
    )
    active = fields.Boolean(default=True, index=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        index=True,
        default=lambda self: self.env.company,
    )
    account_id = fields.Many2one(
        'account.account',
        string='Account',
        index=True,
        required=True,
    )
    start_date = fields.Date(
        string='Start Date',
        default=_default_start_date,
        required=True,
        help='Start date of period',
    )
    end_date = fields.Date(
        string='End Date',
        default=_default_end_date,
        required=True,
        help='End date of period',
    )
    planned_amount = fields.Float(string='Planned Amount', digits=0, required=True, tracking=True)
    planned_amount_100 = fields.Float(
        string='Planned Amount (100)',
        digits=0,
        required=True,
        default=0.0,
        tracking=True,
    )
    ccm_budget_percent = fields.Integer(string='CCM Budget Percent', default=85, tracking=True)
    proposed_amount = fields.Float(
        compute='_compute_proposed_amount',
        string='Proposed Amount',
        digits=0,
        tracking=True,
    )
    percentage = fields.Float(
        string='Percentage', digits=0, required=True, default=0.0, tracking=True,
    )
    duration_days = fields.Integer(compute='_compute_duration_days', readonly=True)
    practical_amount = fields.Float(
        compute='_compute_practical_amount',
        string='Practical Amount',
        store=True,
        digits=0,
        aggregator='sum',
    )
    different_amount = fields.Float(
        compute='_compute_practical_amount',
        string='Remaining Balance',
        digits=0,
    )
    state = fields.Selection(
        selection=[
            ('1', 'Past'),
            ('2', 'Present'),
            ('3', 'Future'),
        ],
        compute='_compute_state',
        store=True,
        default='2',
    )
    account_type = fields.Selection(
        related='account_id.account_type',
        string='Type',
        store=True,
    )
    x_studio_type = fields.Selection(
        related='account_id.account_type',
        string='Type',
        store=True,
    )
    account_type_order = fields.Char(
        string='Account Type Order',
        compute='_compute_account_type_order',
        store=True,
    )
    group_id = fields.Many2one('budgetextension.grouping', string='Grouping', store=True)
    last_2_year_variance_amount = fields.Float(
        compute='_compute_last2year_planned_amount',
        string='Last 2 Year Variance',
        digits=0,
        aggregator='sum',
    )
    last_2_year_planned_amount = fields.Float(
        compute='_compute_last2year_planned_amount',
        string='Last 2 Year Planned Amount',
        digits=0,
    )
    last_2_year_practical_amount = fields.Float(
        compute='_compute_last2year_planned_amount',
        string='Last 2 Year Practical Amount',
        digits=0,
    )
    last_year_planned_amount = fields.Float(
        compute='_compute_lastyear_planned_amount',
        string='Last Year Planned Amount',
        digits=0,
    )
    last_year_variance_amount = fields.Float(
        compute='_compute_lastyear_planned_amount',
        string='Variance',
        store=True,
        digits=0,
        aggregator='sum',
    )
    last_year_planned_amount_100 = fields.Float(
        compute='_compute_lastyear_planned_amount',
        string='Last Year Planned Amount (100)',
        store=True,
        digits=0,
    )
    planned_amount_100_neg = fields.Float(
        string='Planned Amount [Negative]',
        compute='_compute_negative',
        store=True,
        aggregator='sum',
    )
    planned_amount_revised = fields.Float(
        string='Planned Amount (Revised)',
        digits=0,
        store=True,
        tracking=True,
    )
    planned_amount_revised_neg = fields.Float(
        string='Planned Amount (Revised) [Negative]',
        compute='_compute_negative',
        aggregator='sum',
        store=True,
    )
    last_year_practical_amount = fields.Float(
        compute='_compute_lastyear_planned_amount',
        string='Last Year Practical Amount',
        store=True,
        digits=0,
    )
    last_year_practical_amount_neg = fields.Float(
        string='Last Year Practical Amount [Negative]',
        compute='_compute_negative',
        digits=0,
        aggregator='sum',
        store=True,
    )
    last_2_year_practical_amount_neg = fields.Float(
        compute='_compute_negative',
        string='Last 2 Year Practical Amount',
        digits=0,
        aggregator='sum',
        store=True,
    )
    last_year_planned_amount_100_neg = fields.Float(
        compute='_compute_negative',
        string='Last Year Planned Amount (Negative)',
        digits=0,
        aggregator='sum',
        store=True,
    )
    last_2_year_planned_amount_100 = fields.Float(
        compute='_compute_last2year_planned_amount',
        string='Last 2 Year Planned Amount (100)',
        digits=0,
    )
    last_2_year_planned_amount_100_neg = fields.Float(
        compute='_compute_negative',
        string='Last 2 Year Planned Amount (Negative)',
        digits=0,
        aggregator='sum',
        store=True,
    )
    budget_template = fields.Boolean(string='Budget Template', copy=False, default=False)
    tax_currency_rate = fields.Float(string='Tax Currency Rate', default=1450)
    no_overwrite = fields.Boolean(
        string='No Overwrite from Template',
        default=False,
        help='Normally Extended Budget is overwritten by Template Budget. '
             'If you do not want that, check this box.',
    )

    @api.depends('account_type')
    def _compute_account_type_order(self):
        for rec in self:
            account_type = rec.account_type or ''
            rec.account_type_order = (
                '1. Income' if account_type.startswith('income') else '2. Expense'
            )

    def _is_expense_account(self):
        self.ensure_one()
        return (self.account_id.account_type or '').startswith('expense')

    def _practical_company_ids(self):
        """Company filter for posted actuals, including the pre-2022 NPT mapping."""
        self.ensure_one()
        return self._company_ids_for_period(self.end_date)

    def _company_ids_for_period(self, period_end):
        """Company whose posted lines count as actuals for a budget period."""
        self.ensure_one()
        if period_end and period_end <= _HISTORICAL_FY_CUTOFF:
            return [_LEGACY_COMPANY_ID]
        return [self.company_id.id or self.env.company.id]

    def _mark_practical_to_recompute(self):
        """Refresh stored actuals after posted journal items change."""
        if not self:
            return
        for fname in (
            'practical_amount',
            'last_year_practical_amount',
            'last_year_practical_amount_neg',
            'last_2_year_practical_amount_neg',
        ):
            self.env.add_to_compute(self._fields[fname], self)

    def _lookup_company_id(self, period_end):
        """Company used when reading a prior-year budget row."""
        self.ensure_one()
        company_id = self.company_id.id or self.env.company.id
        if period_end and period_end <= _HISTORICAL_FY_CUTOFF:
            return _LEGACY_COMPANY_ID if company_id == _NPT_COMPANY_ID else False
        return company_id

    def _find_period_budget(self, start_date, end_date, company_id):
        self.ensure_one()
        if not company_id or not self.account_id:
            return {}
        rows = self.sudo().search_read(
            [
                ('start_date', '=', start_date),
                ('end_date', '=', end_date),
                ('account_id', '=', self.account_id.id),
                ('company_id', '=', company_id),
            ],
            ['planned_amount', 'planned_amount_100'],
            limit=1,
            order='id desc',
        )
        return rows[0] if rows else {}

    @api.depends(
        'account_id',
        'account_id.account_type',
        'planned_amount_revised',
        'planned_amount_100',
        'last_year_planned_amount_100',
        'last_2_year_planned_amount_100',
        'last_year_practical_amount',
        'last_2_year_practical_amount',
    )
    def _compute_negative(self):
        for budget in self:
            sign = -1 if budget._is_expense_account() else 1
            budget.planned_amount_revised_neg = budget.planned_amount_revised * sign
            budget.planned_amount_100_neg = budget.planned_amount_100 * sign
            budget.last_2_year_planned_amount_100_neg = budget.last_2_year_planned_amount_100 * sign
            budget.last_year_planned_amount_100_neg = budget.last_year_planned_amount_100 * sign
            # budget.x_planned_amount = budget.planned_amount_100_neg
            budget.last_year_practical_amount_neg = budget.last_year_practical_amount * -1
            budget.last_2_year_practical_amount_neg = budget.last_2_year_practical_amount * -1

    def update_planned_amount(self):
        for record in self:
            record.planned_amount = record.proposed_amount

    @api.depends('percentage', 'last_year_planned_amount')
    def _compute_proposed_amount(self):
        for budget in self:
            last_budget = budget.last_year_planned_amount or 0.0
            if last_budget:
                budget.proposed_amount = last_budget + (last_budget * budget.percentage / 100.0)
            else:
                budget.proposed_amount = 0.0

    @api.onchange('planned_amount_revised', 'planned_amount_100', 'ccm_budget_percent')
    def _onchange_allowed_amount(self):
        for rec in self:
            if rec.planned_amount_revised > 0:
                rec.planned_amount = rec.planned_amount_revised
            else:
                rec.planned_amount = (rec.planned_amount_100 * rec.ccm_budget_percent) / 100.0

    @api.depends('account_id', 'start_date', 'end_date', 'planned_amount', 'company_id')
    def _compute_practical_amount(self):
        for budget in self:
            if not budget.account_id or not budget.start_date or not budget.end_date:
                budget.practical_amount = 0.0
                budget.different_amount = budget.planned_amount
                continue
            practical_amount = get_posted_balance(
                budget.env,
                budget.account_id.id,
                budget.start_date,
                budget.end_date,
                company_ids=budget._practical_company_ids(),
            )
            budget.practical_amount = practical_amount
            budget.different_amount = budget.planned_amount - abs(practical_amount)

    @api.depends('account_id', 'start_date', 'end_date', 'company_id', 'planned_amount_100')
    def _compute_lastyear_planned_amount(self):
        for budget in self:
            if not budget.start_date or not budget.end_date:
                budget.last_year_planned_amount = 0.0
                budget.last_year_planned_amount_100 = 0.0
                budget.last_year_practical_amount = 0.0
                budget.last_year_variance_amount = budget.planned_amount_100
                continue
            start_date = budget.start_date + relativedelta(years=-1)
            end_date = budget.end_date + relativedelta(years=-1)
            last_year = budget._find_period_budget(
                start_date,
                end_date,
                budget.company_id.id,
            )
            budget.last_year_planned_amount = last_year.get('planned_amount') or 0.0
            budget.last_year_planned_amount_100 = last_year.get('planned_amount_100') or 0.0
            budget.last_year_practical_amount = get_posted_balance(
                budget.env,
                budget.account_id.id,
                start_date,
                end_date,
                company_ids=budget._company_ids_for_period(end_date),
            )
            budget.last_year_variance_amount = budget.planned_amount_100 - (
                last_year.get('planned_amount_100') or 0.0
            )

    @api.depends('account_id', 'start_date', 'end_date', 'company_id', 'planned_amount_100')
    def _compute_last2year_planned_amount(self):
        for budget in self:
            if not budget.start_date or not budget.end_date:
                budget.last_2_year_planned_amount = 0.0
                budget.last_2_year_practical_amount = 0.0
                budget.last_2_year_planned_amount_100 = 0.0
                budget.last_2_year_variance_amount = budget.planned_amount_100
                continue
            start_date = budget.start_date + relativedelta(years=-2)
            end_date = budget.end_date + relativedelta(years=-2)
            last_2_year = budget._find_period_budget(
                start_date,
                end_date,
                budget._lookup_company_id(end_date),
            )
            budget.last_2_year_planned_amount = last_2_year.get('planned_amount') or 0.0
            budget.last_2_year_practical_amount = get_posted_balance(
                budget.env,
                budget.account_id.id,
                start_date,
                end_date,
                company_ids=budget._company_ids_for_period(end_date),
            )
            budget.last_2_year_planned_amount_100 = last_2_year.get('planned_amount_100') or 0.0
            budget.last_2_year_variance_amount = budget.planned_amount_100 - (
                last_2_year.get('planned_amount') or 0.0
            )

    @api.depends('start_date', 'end_date')
    def _compute_duration_days(self):
        for record in self:
            if not record.start_date or not record.end_date:
                record.duration_days = 0
                continue
            record.duration_days = (record.end_date - record.start_date).days + 1

    @api.depends('end_date')
    def _compute_state(self):
        now = datetime.now()
        for record in self:
            if not record.end_date:
                record.state = '2'
                continue
            end_date = datetime.combine(record.end_date, datetime.min.time())
            e_fiscal_date = self._company_fiscalyear_date(now.year)
            if now >= e_fiscal_date:
                e_fiscal_date = self._company_fiscalyear_date(now.year + 1) + timedelta(days=1)
            s_fiscal_date = self._company_fiscalyear_date(e_fiscal_date.year - 1) + timedelta(days=1)
            if end_date < s_fiscal_date:
                record.state = '1'
            elif end_date > e_fiscal_date:
                record.state = '3'
            else:
                record.state = '2'

    def copy(self, default=None):
        self.ensure_one()
        default = dict(default or {})
        name = self.name
        cc = self.search_count([('name', '=like', _('Copy of %s') % name)])
        if not cc:
            new_name = _('Copy of %s') % name
        else:
            new_name = _('Copy of %s (%r)') % (name, cc)
        default['name'] = new_name
        default['start_date'], default['end_date'] = self._get_suggested_dates()
        return super().copy(default)

    @api.constrains('account_id', 'start_date', 'end_date', 'company_id')
    def _check_account_time_period(self):
        for record in self:
            err_msg = self._get_error_message(record)
            if err_msg:
                raise ValidationError(err_msg)

    @api.onchange('account_id')
    def _onchange_account_id(self):
        if self.account_id:
            self.name = self.account_id.name

    def _cron_compute_state(self):
        self.search([('state', '!=', '1')])._compute_state()

    def _get_suggested_dates(self):
        temp_date = self.search(
            [('account_id', '=', self.account_id.id), ('company_id', '=', self.company_id.id)],
            limit=1,
            order='end_date desc',
        ).end_date
        if temp_date:
            latest_date = datetime.combine(temp_date, datetime.min.time())
            e_fiscal_date = self._company_fiscalyear_date(latest_date.year)
            if latest_date >= e_fiscal_date:
                e_fiscal_date = self._company_fiscalyear_date(latest_date.year + 1)
            if latest_date + timedelta(days=2) > e_fiscal_date:
                latest_date += timedelta(days=2)
            else:
                latest_date += timedelta(days=1)
            return latest_date.date(), self._company_fiscalyear_date(latest_date.year).date()
        return self._default_start_date(), self._default_end_date()

    def _get_error_message(self, record):
        if not record or not record.start_date or not record.end_date:
            return ''
        date_from = datetime.combine(record.start_date, datetime.min.time())
        date_to = datetime.combine(record.end_date, datetime.min.time())
        e_fiscal_date = self._company_fiscalyear_date(date_to.year)
        s_fiscal_date = self._company_fiscalyear_date(date_to.year - 1)
        periods = self.search([
            ('account_id', '=', record.account_id.id),
            ('company_id', '=', record.company_id.id),
            ('start_date', '<=', record.end_date),
            ('end_date', '>=', record.start_date),
            ('id', '!=', record.id),
        ])
        err_msg = []
        if date_to > e_fiscal_date or date_from < s_fiscal_date:
            err_msg.append(_('the year of the dates must be identical'))
        if date_from >= date_to:
            err_msg.append(_('the end date must be subsequent to the start date'))
        if periods:
            err_msg.append(_(
                'the time period should be unique and '
                "shouldn't overlap another budget with the "
                'same account'
            ))
        if err_msg:
            separator = _('and')
            return (' \n%s ' % separator).join(str(msg) for msg in err_msg)
        return ''
