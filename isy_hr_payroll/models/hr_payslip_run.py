# -*- coding: utf-8 -*-
from odoo import models
from odoo.exceptions import UserError


class HrPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    def _compute_state(self):
        # Confirmed payslips are stored as done. The batch follows that:
        # draft -> Ready, done -> Done, paid -> Paid.
        for payslip_run in self:
            states = set(payslip_run.slip_ids.mapped('state'))
            if not states or states & {'draft', 'verify'}:
                payslip_run.state = '01_ready'
            elif states & {'done', 'validated'}:
                payslip_run.state = '02_close'
            elif 'paid' in states:
                payslip_run.state = '03_paid'
            elif states <= {'cancel'}:
                payslip_run.state = '04_cancel'
            else:
                payslip_run.state = '01_ready'

    def generate_payslips(self, version_ids=None, employee_ids=None):
        """Create payslips with the same worked days and salary inputs as a single payslip."""
        self.ensure_one()

        if employee_ids and not version_ids:
            version_ids = self._get_valid_version_ids(employee_ids=employee_ids)
        if not version_ids:
            raise UserError(self.env._(
                "You must select employee(s) version(s) to generate payslip(s)."
            ))

        valid_versions = self.env['hr.version'].browse(version_ids)
        if self.structure_id:
            valid_versions = valid_versions.filtered(
                lambda version: version.structure_type_id.id == self.structure_id.type_id.id
            )

        payslip_model = self.env['hr.payslip']
        default_values = payslip_model.default_get(payslip_model.fields_get())
        payslips_vals = []
        for version in valid_versions[::-1]:
            payslips_vals.append(default_values | {
                'name': self.env._('New Payslip'),
                'employee_id': version.employee_id.id,
                'payslip_run_id': self.id,
                'date_from': self.date_start,
                'date_to': self.date_end,
                'version_id': version.id,
                'company_id': self.company_id.id,
                'struct_id': self.structure_id.id or version.structure_type_id.default_struct_id.id,
            })
        new_slips = payslip_model.with_context(tracking_disable=True).create(payslips_vals)
        self.slip_ids |= new_slips
        self.slip_ids._compute_name()
        new_slips._fill_salary_input_lines()
        self.slip_ids.compute_sheet()
        self.state = '01_ready'
        return 1


    def action_open_payslips(self):
        action = super().action_open_payslips()
        action['domain'] = [('payslip_run_id', '=', self.id)]
        return action

    def action_add_payslips(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Add Payslips',
            'res_model': 'hr.payslip.run.add',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_company_id': self.company_id.id,
            },
        }
