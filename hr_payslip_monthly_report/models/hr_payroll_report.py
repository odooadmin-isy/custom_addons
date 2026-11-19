# -*- coding: utf-8 -*-

from odoo import fields, models
from odoo.tools.sql import SQL, drop_view_if_exists


class HrPayrollReportView(models.Model):
    _name = 'hr.payroll.report.view'
    _description = 'Payslip Analysis'
    _auto = False
    _order = 'date_from desc'

    name = fields.Many2one('hr.employee', string='Employee', readonly=True)
    date_from = fields.Date(string='From', readonly=True)
    date_to = fields.Date(string='To', readonly=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('validated', 'Validated'),
        ('paid', 'Paid'),
        ('cancel', 'Canceled'),
    ], string='Status', readonly=True)
    job_id = fields.Many2one('hr.job', string='Job Title', readonly=True)
    company_id = fields.Many2one('res.company', string='Company', readonly=True)
    department_id = fields.Many2one('hr.department', string='Department', readonly=True)
    net = fields.Float(string='Net Salary', readonly=True, aggregator='sum')

    def init(self):
        drop_view_if_exists(self.env.cr, self._table)
        query = """
            SELECT
                ps.id AS id,
                ps.employee_id AS name,
                ps.job_id AS job_id,
                ps.department_id AS department_id,
                ps.company_id AS company_id,
                ps.date_from AS date_from,
                ps.date_to AS date_to,
                COALESCE(ps.net_wage, 0.0) AS net,
                ps.state AS state
            FROM hr_payslip ps
        """
        self.env.cr.execute(SQL(
            "CREATE OR REPLACE VIEW %s AS (%s)",
            SQL.identifier(self._table),
            SQL(query),
        ))
