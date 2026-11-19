# -*- coding: utf-8 -*-
from datetime import date
import logging

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class EmployeeIncomeStatementWizard(models.TransientModel):
    _name = 'employee.income.statement.wizard'
    _description = 'Employee Income Statement Wizard'

    name = fields.Char(string='Year for')
    date_from = fields.Date(string='Date From')
    date_to = fields.Date(string='Date To')
    tag_ids = fields.Many2many(
        'hr.employee.category',
        string='Employee Tags',
        required=True,
    )

    @api.onchange('name')
    def onchange_name(self):
        if self.name and self.name.isdigit() and len(self.name) == 4:
            self.date_from = date(int(self.name), 1, 1)
            self.date_to = date(int(self.name), 12, 31)
        else:
            self.date_from = False
            self.date_to = False

    def generate_income_statement(self):
        self.ensure_one()
        statement = self.env['employee.income.statement']
        existing = statement.search([
            ('date_from', '=', self.date_from),
            ('date_to', '=', self.date_to),
            ('employee_tag_ids', 'in', self.tag_ids.ids),
        ])
        if existing:
            raise ValidationError(_("Employee Income Statement already exists for this year!"))

        query = """
            SELECT
                slip.employee_id,
                SUM(CASE WHEN categ.code ILIKE %s AND cmpy.short_name = %s THEN line.amount ELSE 0 END) AS isy_amount,
                SUM(CASE WHEN categ.code ILIKE %s AND cmpy.short_name = %s THEN line.amount ELSE 0 END) AS gty_amount,
                SUM(CASE WHEN categ.code ILIKE %s THEN line.amount ELSE 0 END) AS tax_amount
            FROM hr_payslip_line line
            JOIN hr_payslip slip ON slip.id = line.slip_id
            JOIN hr_salary_rule_category categ ON categ.id = line.category_id
            JOIN res_company cmpy ON cmpy.id = slip.company_id
            JOIN employee_category_rel rel ON rel.employee_id = slip.employee_id
            WHERE categ.code ILIKE ANY (ARRAY[%s, %s])
            AND slip.date_from BETWEEN %s AND %s
            AND slip.state IN ('draft', 'validated', 'paid')
            AND rel.category_id IN %s
            GROUP BY slip.employee_id
        """
        params = [
            '%basic%', 'ISYA',
            '%basic%', 'GTY',
            '%DED%',
            '%basic%', '%DED%',
            self.date_from, self.date_to,
            tuple(self.tag_ids.ids),
        ]
        _logger.info("Generating employee income statements for %s", self.name)
        self.env.cr.execute(query, params)

        for row in self.env.cr.fetchall():
            statement.create({
                'name': self.name,
                'date_from': self.date_from,
                'date_to': self.date_to,
                'employee_id': row[0],
                'isy_amount': row[1],
                'gty_amount': row[2],
                'tax_amount': row[3],
            })
        return True
