# -*- coding: utf-8 -*-
from odoo import fields, models, tools


class EmployeePayableReceivableReport(models.Model):
    _name = 'employee.payable.receivable.report'
    _description = 'Employee Payable Receivable Analysis Report'
    _auto = False
    _rec_name = 'name'
    _order = 'request_date desc'

    name = fields.Char('Reference', readonly=True)
    request_date = fields.Datetime('Requested Date', readonly=True)
    employee_id = fields.Many2one('hr.employee', 'Employee', readonly=True)
    adv_exp_type = fields.Selection(
        [('advance', 'Receivable'), ('expense', 'Payable')],
        string='Type',
        readonly=True,
    )
    balance = fields.Float('Balance', readonly=True)
    currency_id = fields.Many2one('res.currency', readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE VIEW employee_payable_receivable_report AS (
                SELECT
                    aml.id AS id,
                    COALESCE(am.name, am.ref, aml.name) AS name,
                    am.date::timestamp AS request_date,
                    emp.id AS employee_id,
                    aml.currency_id AS currency_id,
                    CASE
                        WHEN acc.account_type = 'asset_receivable' THEN 'advance'
                        ELSE 'expense'
                    END AS adv_exp_type,
                    CASE
                        WHEN acc.account_type = 'asset_receivable'
                            THEN aml.amount_residual_currency
                        ELSE -aml.amount_residual_currency
                    END AS balance
                FROM account_move_line aml
                JOIN account_move am ON am.id = aml.move_id
                JOIN account_account acc ON acc.id = aml.account_id
                JOIN hr_employee emp ON emp.work_contact_id = aml.partner_id
                WHERE am.state = 'posted'
                    AND aml.partner_id IS NOT NULL
                    AND acc.account_type IN ('asset_receivable', 'liability_payable')
                    AND aml.amount_residual_currency != 0
            )
        """)
