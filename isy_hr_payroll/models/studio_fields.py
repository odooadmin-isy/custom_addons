# -*- coding: utf-8 -*-
from odoo import api, fields, models

# Studio formulas on hr.version. Declaring the fields here replaces the
# manual field, so the compute has to live on the Python field.
_LOCAL_RETIREMENT_RATE_PARAM = 'isy.local_retirement_rate'
_EXPAT_RETIREMENT_RATE_PARAM = 'isy.expat_retirement_rate'
_GREG_RETIREMENT_RATE_PARAM = 'isy.greg_retirement_rate'
_DEFAULT_LOCAL_RETIREMENT_RATE = 0.18
_DEFAULT_EXPAT_RETIREMENT_RATE = 0.08333
_DEFAULT_GREG_RETIREMENT_RATE = 0.12


class HrVersionStudioFields(models.Model):
    _inherit = 'hr.version'

    x_studio_department = fields.Many2one('hr.department', related='employee_id.department_id', string='Department', store=True)
    x_studio_job_title = fields.Char(string='Job Title', related='employee_id.job_title')
    x_studio_job_title_1 = fields.Char(string='Job Title')
    x_studio_to_calculate = fields.Float(string='To Calculate')
    x_studio_local_annual_retirement_1 = fields.Float(
        string='Local Annual Retirement 1',
        compute='_compute_studio_salary_amounts',
        store=True,
        readonly=False,
    )
    x_studio_local_monthly_retirement_1 = fields.Float(
        string='Local Monthly Retirement 1',
        compute='_compute_studio_salary_amounts',
        store=True,
        readonly=False,
    )
    x_studio_monthly_salary_1 = fields.Float(
        string='Monthly Salary 1',
        compute='_compute_studio_salary_amounts',
        store=True,
        readonly=False,
    )
    x_studio_annual_retirement = fields.Float(string='Annual Retirement')
    x_studio_monthly_salary = fields.Float(
        string='Monthly Salary',
        compute='_compute_studio_salary_amounts',
        store=True,
        readonly=False,
    )
    x_studio_monthly_retirement = fields.Float(string='Monthly Retirement')
    x_studio_spouse_allowance = fields.Float(string='Spouse Allowance')
    x_studio_registered_child = fields.Integer(string='Registered Child')
    x_studio_registered_parent = fields.Float(string='Registered Parent')
    x_studio_health_allowance = fields.Float(string='Health Allowance')
    x_studio_transportation_allowance = fields.Float(string='Transportation Allowance')
    x_studio_meal_and_uniform_allowance = fields.Float(string='Meal and Uniform Allowance')
    x_studio_income_tax = fields.Float(string='Income Tax (MMK)')
    x_studio_loan = fields.Float(string='Loan')
    x_studio_loan_interest = fields.Float(string='Loan Interest')
    x_studio_phone_allowance_1 = fields.Float(string='Phone Allowance')
    x_studio_uob_bank = fields.Float(string='UOB Bank')
    x_studio_local_bank = fields.Float(string='Deposit into Local Bank (USD account)')
    x_studio_local_bank_k = fields.Float(string='Amount in USD to be converted in Kyat cash')
    x_studio_petty_cash = fields.Float(string='Petty Cash')
    x_studio_401k = fields.Float(string='401K')
    x_studio_overseas_bank = fields.Float(string='Overseas Bank')
    x_studio_expatriate_annual_retirement = fields.Float(
        string='Expatriate Annual Retirement',
        compute='_compute_studio_salary_amounts',
        store=True,
        readonly=False,
    )
    x_studio_expatriate_monthly_retirement = fields.Float(
        string='Expatriate Monthly Retirement',
        compute='_compute_studio_salary_amounts',
        store=True,
        readonly=False,
    )
    x_studio_greg_annual_retirement = fields.Float(
        string='Greg Annual Retirement',
        compute='_compute_studio_salary_amounts',
        store=True,
        readonly=False,
    )
    x_studio_greg_monthly_retirerment = fields.Float(
        string='Greg Monthly Retirerment',
        compute='_compute_studio_salary_amounts',
        store=True,
        readonly=False,
    )
    x_studio_monthly_wage = fields.Monetary(
        string='Monthly Wage',
        compute='_compute_studio_monthly_wage',
        store=True,
        readonly=True,
    )

    def _retirement_rate(self, key, default):
        value = self.env['ir.config_parameter'].sudo().get_param(key, default)
        try:
            return float(value)
        except (TypeError, ValueError):
            return float(default)

    @api.depends('x_studio_to_calculate')
    def _compute_studio_salary_amounts(self):
        local_rate = self._retirement_rate(
            _LOCAL_RETIREMENT_RATE_PARAM, _DEFAULT_LOCAL_RETIREMENT_RATE)
        expat_rate = self._retirement_rate(
            _EXPAT_RETIREMENT_RATE_PARAM, _DEFAULT_EXPAT_RETIREMENT_RATE)
        greg_rate = self._retirement_rate(
            _GREG_RETIREMENT_RATE_PARAM, _DEFAULT_GREG_RETIREMENT_RATE)
        for rec in self:
            base = rec.x_studio_to_calculate or 0.0
            rec.x_studio_monthly_salary = base / 12.0
            rec.x_studio_monthly_salary_1 = base / 12.0
            rec.x_studio_local_annual_retirement_1 = base * local_rate
            rec.x_studio_local_monthly_retirement_1 = (base * local_rate) / 12.0
            rec.x_studio_expatriate_annual_retirement = base * expat_rate
            rec.x_studio_expatriate_monthly_retirement = (base * expat_rate) / 12.0
            rec.x_studio_greg_annual_retirement = base * greg_rate
            rec.x_studio_greg_monthly_retirerment = (base * greg_rate) / 12.0

    @api.depends('wage')
    def _compute_studio_monthly_wage(self):
        for rec in self:
            rec.x_studio_monthly_wage = (rec.wage or 0.0) / 12.0
