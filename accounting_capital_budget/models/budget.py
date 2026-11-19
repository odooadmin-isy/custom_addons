# -*- coding: utf-8 -*-

from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT


class CapitalBudget(models.Model):
    _name = 'capital.budget'
    _description = 'Capital Budget for a fiscal year'
    _order = 'end_date desc'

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
        e_fiscal_date = self._company_fiscalyear_date(now.year)
        if now < e_fiscal_date:
            temp = self._company_fiscalyear_date(now.year - 1)
        else:
            temp = e_fiscal_date
        return (temp + timedelta(days=1)).date()

    @api.model
    def _default_end_date(self):
        now = datetime.now()
        e_fiscal_date = self._company_fiscalyear_date(now.year)
        if now < e_fiscal_date:
            temp = e_fiscal_date
        else:
            temp = self._company_fiscalyear_date(now.year + 1)
        return temp.date()

    name = fields.Char(
        string='Budget Name',
        required=True,
        help='Required to distinguish the budgets',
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
    planned_amount = fields.Float(string='Budget Amount', digits=0, required=True)
    last_year_planned_amount = fields.Float(
        compute='_compute_planned_amount',
        string='Previous Year Budget',
        digits=0,
    )
    duration_days = fields.Integer(compute='_compute_duration_days', readonly=True)
    practical_amount = fields.Float(
        compute='_compute_practical_amount',
        string='Actual Amount',
        digits=0,
    )
    different_amount = fields.Float(
        compute='_compute_different_amount',
        string='Variance',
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

    @api.depends('start_date', 'end_date', 'account_id')
    def _compute_planned_amount(self):
        for budget in self:
            if not budget.start_date or not budget.end_date or not budget.account_id:
                budget.last_year_planned_amount = 0.0
                continue
            start_date = budget.start_date + relativedelta(years=-1)
            end_date = budget.end_date + relativedelta(years=-1)
            last_year_budget = self.search([
                ('start_date', '=', start_date),
                ('end_date', '=', end_date),
                ('account_id', '=', budget.account_id.id),
            ], limit=1)
            budget.last_year_planned_amount = last_year_budget.planned_amount if last_year_budget else 0.0

    @api.depends('planned_amount', 'last_year_planned_amount')
    def _compute_different_amount(self):
        for line in self:
            line.different_amount = line.planned_amount - line.last_year_planned_amount

    @api.depends('account_id', 'start_date', 'end_date')
    def _compute_practical_amount(self):
        MoveLine = self.env['account.move.line']
        for line in self:
            if not line.account_id or not line.start_date or not line.end_date:
                line.practical_amount = 0.0
                continue
            grouped = MoveLine._read_group(
                [
                    ('account_id', '=', line.account_id.id),
                    ('date', '>=', line.start_date),
                    ('date', '<=', line.end_date),
                ],
                aggregates=['debit:sum'],
            )
            line.practical_amount = (grouped[0][0] or 0.0) if grouped else 0.0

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

    @api.constrains('account_id', 'start_date', 'end_date')
    def _check_account_time_period(self):
        for record in self:
            err_msg = self._get_error_message(record)
            if err_msg:
                raise ValidationError(err_msg)

    @api.onchange('account_id')
    def _onchange_account_id(self):
        if self.account_id and self.account_id != self._origin.account_id:
            self.start_date, self.end_date = self._get_suggested_dates()
            self.name = _('%s Budget %s') % (
                self.account_id.code,
                self.end_date.year if self.end_date else '',
            )

    @api.onchange('name')
    def _onchange_name(self):
        """Suggest an account for the budget"""
        if self.name:
            possible_accounts = self.name.split(' ')
            for possible_account in possible_accounts:
                if possible_account.isdigit():
                    new_acc = self.env['account.account'].search(
                        [('code', '=', possible_account)],
                        limit=1,
                    )
                    if new_acc:
                        self.account_id = new_acc
                        return

    def _cron_compute_state(self):
        self.search([('state', '!=', '1')])._compute_state()

    def _get_suggested_dates(self):
        temp_date = self.search(
            [('account_id', '=', self.account_id.id)],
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
            start_date = latest_date.date()
            end_date = self._company_fiscalyear_date(latest_date.year).date()
            return start_date, end_date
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
