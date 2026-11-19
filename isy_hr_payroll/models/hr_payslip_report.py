from odoo import api, models

INVISIBLE_KEYWORDS = ['Retirement', 'Allowance', 'Fund']
EXCLUDED_KEYWORDS = ['Monthly Severance', 'Allowance']


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    def get_visible_lines(self):
        """Return payslip lines excluding INVISIBLE_KEYWORDS."""
        self.ensure_one()
        return self.line_ids.filtered(
            lambda line: line.appears_on_payslip
            and line.amount
            and not any(keyword in (line.name or '') for keyword in INVISIBLE_KEYWORDS)
        )

    def get_excluded_amount(self):
        """Sum of lines matching EXCLUDED_KEYWORDS."""
        self.ensure_one()
        return sum(self.line_ids.filtered(
            lambda line: any(keyword in (line.name or '') for keyword in EXCLUDED_KEYWORDS)
        ).mapped('amount'))

    def get_adjusted_net(self):
        """NET amount minus excluded lines."""
        self.ensure_one()
        net_amount = sum(self.line_ids.filtered(
            lambda line: (
                'NETLIT' in (line.code or '') or 'NETES' in (line.code or '')
            ) and 'PETTY' not in (line.code or '')
        ).mapped('amount'))
        return net_amount - self.get_excluded_amount()

    def get_monthly_gross_salary(self):
        """Monthly Gross Salary total."""
        self.ensure_one()
        return sum(self.line_ids.filtered(
            lambda line: 'Monthly Salary' in (line.name or '')
        ).mapped('amount'))


class HrPayslipReportHandler(models.AbstractModel):
    _name = 'report.isy_hr_payroll.report_payslip_template'
    _description = 'Payslip PDF Report Handler'

    @api.model
    def _get_report_values(self, docids, data=None):
        return {
            'doc_ids': docids,
            'doc_model': 'hr.payslip',
            'docs': self.env['hr.payslip'].browse(docids),
        }
