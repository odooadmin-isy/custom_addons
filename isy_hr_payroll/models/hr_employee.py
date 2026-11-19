# -*- coding: utf-8 -*-
from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    # Own columns, not the version fields delegated by _inherits.
    # Every employee version then follows these values.
    department_id = fields.Many2one('hr.department', tracking=True, index=True)
    job_id = fields.Many2one('hr.job', string='Job Position', tracking=True, index=True)
    job_title = fields.Char(
        compute='_compute_job_title',
        inverse='_inverse_job_title',
        store=True,
        readonly=False,
        tracking=True,
    )
    is_custom_job_title = fields.Boolean(compute='_compute_is_custom_job_title', store=True)

    @api.depends('job_id.name')
    def _compute_job_title(self):
        for employee in self.filtered('job_id'):
            if employee._origin.job_id != employee.job_id or not employee.is_custom_job_title:
                employee.job_title = employee.job_id.name

    def _inverse_job_title(self):
        for employee in self:
            employee.is_custom_job_title = employee.job_title != (employee.job_id.name or False)

    @api.depends('job_id')
    def _compute_is_custom_job_title(self):
        for employee in self.filtered('job_id'):
            if employee._origin.job_id != employee.job_id:
                employee.is_custom_job_title = False

    version_contract_count = fields.Integer(
        compute='_compute_version_contract_count',
        groups='hr.group_hr_user',
    )
    first_contract_date = fields.Date(
        string='In Contract Since',
        compute='_compute_first_contract_date',
        groups='hr.group_hr_user',
    )
    contract_warning = fields.Boolean(
        compute='_compute_contract_warning',
        groups='hr.group_hr_user',
    )

    def _compute_version_contract_count(self):
        counts = dict(self.env['hr.version']._read_group(
            [('employee_id', 'in', self.ids)],
            ['employee_id'],
            ['id:count'],
        ))
        for employee in self:
            employee.version_contract_count = counts.get(employee, 0)

    @api.depends(
        'version_ids.contract_date_start',
        'version_ids.contract_date_end',
        'version_ids.date_version',
        'version_ids.active',
    )
    def _compute_first_contract_date(self):
        for employee in self:
            employee.first_contract_date = employee.sudo()._get_first_contract_date()

    @api.depends(
        'version_ids.contract_date_start',
        'version_ids.contract_date_end',
        'version_ids.active',
    )
    def _compute_contract_warning(self):
        today = fields.Date.context_today(self)
        running = self.env['hr.version'].sudo().search([
            ('employee_id', 'in', self.ids),
            ('active', '=', True),
            ('contract_date_start', '!=', False),
            ('contract_date_start', '<=', today),
            '|', ('contract_date_end', '=', False),
            ('contract_date_end', '>=', today),
        ])
        running_employees = set(running.employee_id.ids)
        for employee in self:
            employee.contract_warning = employee.id not in running_employees

    def action_open_employee_versions(self):
        """Open the contracts (hr.version) of this employee."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Contracts',
            'res_model': 'hr.version',
            'view_mode': 'list,form',
            'views': [
                (self.env.ref('isy_hr_payroll.hr_employee_contract_list').id, 'list'),
                (self.env.ref('isy_hr_payroll.hr_employee_contract_form').id, 'form'),
            ],
            'domain': [
                ('employee_id', '=', self.id),
                ('contract_date_start', '!=', False),
                ('company_id', 'in', self.env.companies.ids),
            ],
            'context': {'default_employee_id': self.id},
        }

    def action_open_payslips(self):
        self.ensure_one()
        action = super().action_open_payslips()
        context = dict(action.get('context') or {})
        context.pop('search_default_group_by_version_id', None)
        context['search_default_group_by_batch'] = 1
        action['context'] = context
        return action

    def _get_version(self, date=fields.Date.today()):
        """Version in effect on ``date`` for the company selected on the payslip.

        Employees keep a record on each company with the same start date. The
        selected company decides which of those records is used.
        """
        self.ensure_one()
        versions = self.version_ids.filtered(lambda v: v.active) or self.with_context(active_test=False).version_ids
        if not versions:
            return self.env['hr.version']
        company_versions = versions.filtered(lambda v: v.company_id == self.env.company)
        chosen = company_versions or versions
        filtered_versions = chosen.filtered_domain([('date_version', '<=', date)])
        return max(filtered_versions, key=lambda v: v.date_version) if filtered_versions else chosen[0]


class HrVersion(models.Model):
    _inherit = 'hr.version'

    department_id = fields.Many2one(
        related='employee_id.department_id',
        store=True,
        readonly=False,
        check_company=False,
    )
    job_id = fields.Many2one(
        related='employee_id.job_id',
        store=True,
        readonly=False,
        check_company=False,
    )
    job_title = fields.Char(
        related='employee_id.job_title',
        store=True,
        readonly=False,
    )


class HrDepartment(models.Model):
    _inherit = 'hr.department'

    # Empty company means the department is shared by every company.
    company_id = fields.Many2one(default=False)


class HrJob(models.Model):
    _inherit = 'hr.job'

    # Empty company means the job position is shared by every company.
    company_id = fields.Many2one(default=False)
