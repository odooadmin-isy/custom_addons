from datetime import timedelta

from odoo import api, fields, models


class HrPayslipLine(models.Model):
    _inherit = 'hr.payslip.line'

    prev_month_salary = fields.Monetary(
        string='Last Month Salary',
        compute='_compute_prev_sal',
        store=True,
        currency_field='currency_id',
    )
    variance = fields.Monetary(
        string='Variance',
        compute='_compute_variance',
        store=True,
        currency_field='currency_id',
    )

    def _get_net_category(self):
        return self.env.ref('hr_payroll.NET', raise_if_not_found=False)

    @api.depends('total', 'date_from', 'date_to', 'employee_id', 'category_id')
    def _compute_prev_sal(self):
        net_category = self._get_net_category()
        for line in self:
            line.prev_month_salary = 0.0
            if not net_category or line.category_id != net_category or not line.date_from or not line.employee_id:
                continue
            previous_line = self.search([
                ('date_to', '=', line.date_from - timedelta(days=1)),
                ('employee_id', '=', line.employee_id.id),
                ('category_id', '=', net_category.id),
            ], limit=1)
            line.prev_month_salary = previous_line.total if previous_line else 0.0

    @api.depends('total', 'prev_month_salary', 'category_id')
    def _compute_variance(self):
        net_category = self._get_net_category()
        for line in self:
            if net_category and line.category_id == net_category:
                line.variance = line.total - line.prev_month_salary
            else:
                line.variance = 0.0
