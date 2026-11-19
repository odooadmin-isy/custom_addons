# -*- coding: utf-8 -*-
from odoo import fields, models


class HrVersionStudioFields(models.Model):
    _inherit = 'hr.version'

    x_studio_department = fields.Many2one('hr.department', related='employee_id.department_id', string='Department', store=True)
    x_studio_job_title = fields.Char(string='Job Title', related='employee_id.job_title')
    x_studio_job_title_1 = fields.Char(string='Job Title')
    x_studio_to_calculate = fields.Float(string='To Calculate')
    x_studio_local_annual_retirement_1 = fields.Float(string='Local Annual Retirement 1')
    x_studio_local_monthly_retirement_1 = fields.Float(string='Local Monthly Retirement 1')
    x_studio_monthly_salary_1 = fields.Float(string='Monthly Salary 1')
    x_studio_annual_retirement = fields.Float(string='Annual Retirement')
    x_studio_monthly_salary = fields.Float(string='Monthly Salary')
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
    x_studio_expatriate_annual_retirement = fields.Float(string='Expatriate Annual Retirement')
    x_studio_expatriate_monthly_retirement = fields.Float(string='Expatriate Monthly Retirement')
    x_studio_greg_annual_retirement = fields.Float(string='Greg Annual Retirement')
    x_studio_greg_monthly_retirerment = fields.Float(string='Greg Monthly Retirerment')
