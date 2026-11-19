# -*- coding: utf-8 -*-
from odoo import api, fields, models


class EmployeeIncomeStatement(models.Model):
    _name = 'employee.income.statement'
    _description = 'Employee Income Statement'
    _inherit = ['mail.thread']

    name = fields.Char(string='Year for')
    date_from = fields.Date(string='Date From', required=True)
    date_to = fields.Date(string='Date To', required=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id', string='Currency')
    employee_tag_ids = fields.Many2many(
        'hr.employee.category',
        'employee_income_statement_employee_category_rel',
        'employee_id',
        'category_id',
        related='employee_id.category_ids',
        string='Employee Tags',
        store=True,
        depends=['employee_id', 'employee_id.category_ids'],
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('check', 'Checked'),
    ], string='State', default='draft', tracking=True)

    isy_amount = fields.Float(string='ISY Amount', tracking=True)
    gty_amount = fields.Float(string='GTY Amount', tracking=True)
    tax_amount = fields.Float(string='Tax Amount', tracking=True)
    gross_amount = fields.Float(
        string='Gross Amount',
        compute='_compute_gross_amount',
        tracking=True,
    )
    net_amount = fields.Float(
        string='Net Amount',
        compute='_compute_net_amount',
        tracking=True,
    )

    @api.depends('isy_amount', 'gty_amount')
    def _compute_gross_amount(self):
        for rec in self:
            rec.gross_amount = rec.isy_amount + rec.gty_amount

    @api.depends('gross_amount', 'tax_amount')
    def _compute_net_amount(self):
        for rec in self:
            rec.net_amount = rec.gross_amount - rec.tax_amount

    def btn_check(self):
        self.state = 'check'

    def btn_draft(self):
        self.state = 'draft'
