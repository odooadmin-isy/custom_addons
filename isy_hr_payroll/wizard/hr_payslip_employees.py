# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError


class HrPayslipEmployees(models.TransientModel):
    _name = 'hr.payslip.employees'
    _description = 'Generate payslips for all selected employees'

    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    structure_id = fields.Many2one('hr.payroll.structure', string='Salary Structure')
    department_id = fields.Many2one('hr.department', string='Department')
    employee_ids = fields.Many2many('hr.employee', string='Employees')

    @api.onchange('department_id')
    def _onchange_department_id(self):
        if not self.department_id:
            return
        self.employee_ids = self.env['hr.employee'].search([
            ('department_id', 'child_of', self.department_id.id),
        ])

    def compute_sheet(self):
        self.ensure_one()
        run = self.env['hr.payslip.run'].browse(self.env.context.get('active_id'))
        if not run:
            raise UserError(self.env._('Save the payslip batch before generating payslips.'))
        employees = self.employee_ids - run.slip_ids.employee_id
        if not employees:
            raise UserError(self.env._('You must select employee(s) to generate payslip(s).'))

        version_ids = run._get_valid_version_ids(
            structure_id=self.structure_id.id or None,
            employee_ids=employees.ids,
        )
        if not version_ids:
            raise UserError(self.env._(
                'No running contract for %(company)s was found for the selected employees.',
                company=run.company_id.name,
            ))

        before_ids = set(run.slip_ids.ids)
        run.generate_payslips(version_ids=version_ids)
        if self.structure_id:
            new_slips = run.slip_ids.filtered(lambda slip: slip.id not in before_ids)
            new_slips.write({'struct_id': self.structure_id.id})
            new_slips.compute_sheet()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.payslip.run',
            'view_mode': 'form',
            'views': [(False, 'form')],
            'res_id': run.id,
        }


class HrPayslipRunAdd(models.TransientModel):
    _name = 'hr.payslip.run.add'
    _description = 'Add existing payslips to a batch'

    company_id = fields.Many2one('res.company')
    payslip_ids = fields.Many2many(
        'hr.payslip',
        string='Payslips',
        domain="[('payslip_run_id', '=', False), ('state', '=', 'draft'), ('company_id', '=', company_id)]",
    )

    def action_add(self):
        self.ensure_one()
        run = self.env['hr.payslip.run'].browse(self.env.context.get('active_id'))
        if not run:
            raise UserError(self.env._('Save the payslip batch before adding payslips.'))
        if not self.payslip_ids:
            raise UserError(self.env._('Select payslips to add to the batch.'))
        self.payslip_ids.write({
            'payslip_run_id': run.id,
            'date_from': run.date_start,
            'date_to': run.date_end,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.payslip.run',
            'view_mode': 'form',
            'views': [(False, 'form')],
            'res_id': run.id,
        }
