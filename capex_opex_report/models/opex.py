# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.osv import expression
from odoo.tools import float_round
from odoo.addons.accounting_budget_extension_V7.models.month_line_mixin import get_posted_balance

OPEX_PARENT_FIELDS = (
    'july_opex_id',
    'aug_opex_id',
    'sep_opex_id',
    'oct_opex_id',
    'nov_opex_id',
    'dec_opex_id',
    'jan_opex_id',
    'feb_opex_id',
    'mar_opex_id',
    'apr_opex_id',
    'may_opex_id',
    'jun_opex_id',
)

MONTH_LINE_FIELDS = (
    ('lines_july', 'budget_july', 'actual_july'),
    ('lines_aug', 'budget_aug', 'actual_aug'),
    ('lines_sep', 'budget_sep', 'actual_sep'),
    ('lines_oct', 'budget_oct', 'actual_oct'),
    ('lines_nov', 'budget_nov', 'actual_nov'),
    ('lines_dec', 'budget_dec', 'actual_dec'),
    ('lines_jan', 'budget_jan', 'actual_jan'),
    ('lines_feb', 'budget_feb', 'actual_feb'),
    ('lines_mar', 'budget_mar', 'actual_mar'),
    ('lines_apr', 'budget_apr', 'actual_apr'),
    ('lines_may', 'budget_may', 'actual_may'),
    ('lines_jun', 'budget_jun', 'actual_jun'),
)


class ISYOpex(models.Model):
    _name = 'isy.opex'
    _description = 'Monthly Opex Report'
    _order = 'sequence, id'

    name = fields.Char('Name', required=True)
    active = fields.Boolean('Active', default=True)
    show_only_actual = fields.Boolean('Show only Actual?')
    sequence = fields.Integer('Sequence', default=1)
    budget_total = fields.Float('Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_total = fields.Float('Actual', digits=(16, 0), compute='_compute_monthly')
    percentage = fields.Float('Percentage (%)', digits=(16, 2), compute='_compute_monthly')
    o_type = fields.Many2one('isy.opex.type', 'Type', required=True)
    budget_july = fields.Float('July Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_july = fields.Float('July Actual', digits=(16, 0), compute='_compute_monthly')
    budget_aug = fields.Float('August Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_aug = fields.Float('August Actual', digits=(16, 0), compute='_compute_monthly')
    budget_sep = fields.Float('September Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_sep = fields.Float('September Actual', digits=(16, 0), compute='_compute_monthly')
    budget_oct = fields.Float('October Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_oct = fields.Float('October Actual', digits=(16, 0), compute='_compute_monthly')
    budget_nov = fields.Float('November Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_nov = fields.Float('November Actual', digits=(16, 0), compute='_compute_monthly')
    budget_dec = fields.Float('December Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_dec = fields.Float('December Actual', digits=(16, 0), compute='_compute_monthly')
    budget_jan = fields.Float('January Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_jan = fields.Float('January Actual', digits=(16, 0), compute='_compute_monthly')
    budget_feb = fields.Float('February Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_feb = fields.Float('February Actual', digits=(16, 0), compute='_compute_monthly')
    budget_mar = fields.Float('March Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_mar = fields.Float('March Actual', digits=(16, 0), compute='_compute_monthly')
    budget_apr = fields.Float('April Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_apr = fields.Float('April Actual', digits=(16, 0), compute='_compute_monthly')
    budget_may = fields.Float('May Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_may = fields.Float('May Actual', digits=(16, 0), compute='_compute_monthly')
    budget_jun = fields.Float('June Budget', digits=(16, 0), compute='_compute_monthly', store=True)
    actual_jun = fields.Float('June Actual', digits=(16, 0), compute='_compute_monthly')
    f_date = fields.Many2one('account.fiscal.year', 'Year', required=True)
    date_start = fields.Char('Start Year', compute='_compute_date', store=True)
    date_end = fields.Char('End Year', compute='_compute_date', store=True)
    date_to_forreport = fields.Date('Actual End Date for Report', required=True)
    date_from = fields.Date('Start Date', compute='_compute_date', store=True)
    date_to = fields.Date('End Date', compute='_compute_date', store=True)
    lines_july = fields.One2many('isy.opex.line', 'july_opex_id', 'July Lines')
    lines_aug = fields.One2many('isy.opex.line', 'aug_opex_id', 'August Lines')
    lines_sep = fields.One2many('isy.opex.line', 'sep_opex_id', 'September Lines')
    lines_oct = fields.One2many('isy.opex.line', 'oct_opex_id', 'October Lines')
    lines_nov = fields.One2many('isy.opex.line', 'nov_opex_id', 'November Lines')
    lines_dec = fields.One2many('isy.opex.line', 'dec_opex_id', 'December Lines')
    lines_jan = fields.One2many('isy.opex.line', 'jan_opex_id', 'January Lines')
    lines_feb = fields.One2many('isy.opex.line', 'feb_opex_id', 'February Lines')
    lines_mar = fields.One2many('isy.opex.line', 'mar_opex_id', 'March Lines')
    lines_apr = fields.One2many('isy.opex.line', 'apr_opex_id', 'April Lines')
    lines_may = fields.One2many('isy.opex.line', 'may_opex_id', 'May Lines')
    lines_jun = fields.One2many('isy.opex.line', 'jun_opex_id', 'June Lines')
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        index=True,
    )

    @api.depends('f_date', 'f_date.date_from', 'f_date.date_to')
    def _compute_date(self):
        for rec in self:
            if rec.f_date and rec.f_date.date_from and rec.f_date.date_to:
                rec.date_start = rec.f_date.date_from.strftime('%Y')
                rec.date_end = rec.f_date.date_to.strftime('%Y')
                rec.date_from = rec.f_date.date_from
                rec.date_to = rec.f_date.date_to
            else:
                rec.date_start = False
                rec.date_end = False
                rec.date_from = False
                rec.date_to = False

    @api.depends(
        *[f'{line_f}.budget_amount' for line_f, _budget, _actual in MONTH_LINE_FIELDS],
        *[f'{line_f}.actual_amount' for line_f, _budget, _actual in MONTH_LINE_FIELDS],
    )
    def _compute_monthly(self):
        for rec in self:
            total_budget = 0.0
            total_actual = 0.0
            for line_f, budget_f, actual_f in MONTH_LINE_FIELDS:
                lines = rec[line_f]
                budget_amount = sum(lines.mapped('budget_amount'))
                actual_amount = sum(lines.mapped('actual_amount'))
                rec[budget_f] = float_round(budget_amount / 1000.0, precision_digits=0)
                rec[actual_f] = float_round(actual_amount / 1000.0, precision_digits=0)
                total_budget += budget_amount
                total_actual += actual_amount
            rec.budget_total = float_round(total_budget / 1000.0, precision_digits=0)
            rec.actual_total = float_round(total_actual / 1000.0, precision_digits=0)
            rec.percentage = abs(float_round(rec.actual_total / rec.budget_total, precision_digits=2) * 100) if rec.budget_total else 0.0

    def unlink(self):
        if self:
            domain = expression.OR([[(fname, 'in', self.ids)] for fname in OPEX_PARENT_FIELDS])
            self.env['isy.opex.line'].search(domain).unlink()
        return super().unlink()


class ISYOpexLine(models.Model):
    _name = 'isy.opex.line'
    _description = 'Monthly Opex Report Line'
    _rec_name = 'account_id'

    account_id = fields.Many2one(
        'account.account',
        'Account',
        required=True,
        domain="[('internal_group', 'in', ('income', 'expense'))]",
    )
    budget_id = fields.Many2one('budgetextension.budget', 'Budget')
    budget_planned_amount = fields.Float('Yearly Budget Planned', related='budget_id.planned_amount_100')
    date_start = fields.Date('Start Date', required=True)
    date_end = fields.Date('End Date', required=True)
    budget_amount = fields.Float('Budget Amount', digits=(16, 2), compute='_compute_budget_amount', store=True)
    actual_amount = fields.Float('Actual Amount', digits=(16, 2), compute='_compute_actual')
    july_opex_id = fields.Many2one('isy.opex', 'July Opex', ondelete='cascade')
    aug_opex_id = fields.Many2one('isy.opex', 'August Opex', ondelete='cascade')
    sep_opex_id = fields.Many2one('isy.opex', 'September Opex', ondelete='cascade')
    oct_opex_id = fields.Many2one('isy.opex', 'October Opex', ondelete='cascade')
    nov_opex_id = fields.Many2one('isy.opex', 'November Opex', ondelete='cascade')
    dec_opex_id = fields.Many2one('isy.opex', 'December Opex', ondelete='cascade')
    jan_opex_id = fields.Many2one('isy.opex', 'January Opex', ondelete='cascade')
    feb_opex_id = fields.Many2one('isy.opex', 'February Opex', ondelete='cascade')
    mar_opex_id = fields.Many2one('isy.opex', 'March Opex', ondelete='cascade')
    apr_opex_id = fields.Many2one('isy.opex', 'April Opex', ondelete='cascade')
    may_opex_id = fields.Many2one('isy.opex', 'May Opex', ondelete='cascade')
    jun_opex_id = fields.Many2one('isy.opex', 'June Opex', ondelete='cascade')

    def _get_opex(self):
        self.ensure_one()
        for fname in OPEX_PARENT_FIELDS:
            parent = self[fname]
            if parent:
                return parent
        return self.env['isy.opex']

    @api.onchange('account_id', 'date_start', 'date_end')
    def _onchange_account_id(self):
        for rec in self:
            if rec.account_id and rec.date_start and rec.date_end:
                rec.budget_id = rec.env['budgetextension.budget'].sudo().search([
                    ('account_id', '=', rec.account_id.id),
                    ('start_date', '<=', rec.date_start),
                    ('end_date', '>=', rec.date_end),
                ], limit=1)
            else:
                rec.budget_id = False

    @api.depends(
        'budget_id.planned_amount_100',
        'july_opex_id.o_type',
        'aug_opex_id.o_type',
        'sep_opex_id.o_type',
        'oct_opex_id.o_type',
        'nov_opex_id.o_type',
        'dec_opex_id.o_type',
        'jan_opex_id.o_type',
        'feb_opex_id.o_type',
        'mar_opex_id.o_type',
        'apr_opex_id.o_type',
        'may_opex_id.o_type',
        'jun_opex_id.o_type',
    )
    def _compute_budget_amount(self):
        for rec in self:
            if not rec.budget_id:
                rec.budget_amount = 0.0
                continue
            budget_amount = rec.budget_id.planned_amount_100 / 12.0
            o_type = rec._get_opex().o_type
            if o_type.type and o_type.type.lower() == 'expense':
                rec.budget_amount = budget_amount * -1
            else:
                rec.budget_amount = budget_amount

    @api.depends(
        'account_id',
        'date_start',
        'date_end',
        'july_opex_id.date_to_forreport',
        'aug_opex_id.date_to_forreport',
        'sep_opex_id.date_to_forreport',
        'oct_opex_id.date_to_forreport',
        'nov_opex_id.date_to_forreport',
        'dec_opex_id.date_to_forreport',
        'jan_opex_id.date_to_forreport',
        'feb_opex_id.date_to_forreport',
        'mar_opex_id.date_to_forreport',
        'apr_opex_id.date_to_forreport',
        'may_opex_id.date_to_forreport',
        'jun_opex_id.date_to_forreport',
    )
    def _compute_actual(self):
        for rec in self:
            opex = rec._get_opex()
            date_to_forreport = opex.date_to_forreport
            if not rec.account_id or not rec.date_start or not rec.date_end or not date_to_forreport:
                rec.actual_amount = 0.0
                continue
            date_to = min(rec.date_end, date_to_forreport)
            rec.actual_amount = float_round(
                get_posted_balance(
                    rec.env,
                    rec.account_id.id,
                    rec.date_start,
                    date_to,
                    credit_minus_debit=True,
                ),
                precision_digits=2,
            )

    @api.constrains('budget_amount')
    def _check_budget_amount(self):
        for rec in self:
            if not rec.budget_id:
                continue
            opex = rec._get_opex()
            if not opex:
                continue
            budget = rec.budget_id.sudo()
            lines = self.search(
                [('budget_id', '=', budget.id)]
                + expression.OR([[(fname, '=', opex.id)] for fname in OPEX_PARENT_FIELDS])
            )
            budget_amt = round(float_round(sum(lines.mapped('budget_amount')), precision_digits=2), 2)
            if round(abs(budget.planned_amount_100)) < round(abs(budget_amt)):
                raise UserError(
                    'Total Monthly Budget Amount is %s over %s of %s.'
                    % (budget_amt, budget.planned_amount_100, budget.name)
                )

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for rec in self:
            if not rec.date_start or not rec.date_end:
                continue
            opex = rec._get_opex()
            if opex and opex.date_start and opex.date_end:
                start_year = str(rec.date_start)[0:4]
                end_year = str(rec.date_end)[0:4]
                if start_year < opex.date_start and end_year > opex.date_end:
                    raise UserError('Date is out of range.')


class ISYOpexType(models.Model):
    _name = 'isy.opex.type'
    _description = 'Opex Type'
    _order = 'sequence, id'

    name = fields.Char('Name', required=True)
    sequence = fields.Integer('Sequence', default=1)
    type = fields.Selection(
        [('income', 'Income'), ('expense', 'Expense')],
        string='Type',
        required=True,
    )


class ISYOpexGroup(models.Model):
    _name = 'isy.opex.group'
    _description = 'Opex Group'
    _order = 'sequence, id'

    name = fields.Char('Name', required=True)
    account_ids = fields.Many2many('account.account', string='Accounts')
    sequence = fields.Integer('Sequence', default=1)
