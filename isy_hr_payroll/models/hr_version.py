# -*- coding: utf-8 -*-
from odoo import api, fields, models


class HrVersion(models.Model):
    _inherit = 'hr.version'

    # Expatriate staff have one active version per company on the same date.
    _check_unique_date_version = models.UniqueIndex(
        '(employee_id, company_id, date_version) WHERE active = TRUE AND employee_id IS NOT NULL',
    )

    contract_status = fields.Selection(
        [
            ('new', 'New'),
            ('running', 'Running'),
            ('expired', 'Expired'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        compute='_compute_contract_status',
        store=True,
        group_expand=True,
    )

    @api.depends('company_id')
    def _compute_structure_type_id(self):
        default_by_company = {}

        def _default_for_company(company):
            found = default_by_company.get(company.id)
            if found is None:
                found = self.env['hr.payroll.structure.type'].search(
                    [('company_id', '=', company.id)], limit=1,
                )
                default_by_company[company.id] = found
            return found

        for version in self:
            current = version.structure_type_id
            if current and current.company_id == version.company_id:
                continue
            version.structure_type_id = _default_for_company(version.company_id)

    @api.depends('active', 'contract_date_start', 'contract_date_end')
    def _compute_contract_status(self):
        today = fields.Date.context_today(self)
        for version in self:
            if not version.active:
                version.contract_status = 'cancelled'
            elif version.contract_date_end and version.contract_date_end <= today:
                version.contract_status = 'expired'
            elif not version.contract_date_start or version.contract_date_start > today:
                version.contract_status = 'new'
            else:
                version.contract_status = 'running'

    employee_contract_count = fields.Integer(
        compute='_compute_employee_contract_count',
        groups='hr_payroll.group_hr_payroll_user',
    )

    def _compute_employee_contract_count(self):
        employees = self.employee_id
        version_counts = {}
        if employees:
            version_counts = dict(self.env['hr.version']._read_group(
                [('employee_id', 'in', employees.ids)],
                ['employee_id'],
                ['id:count'],
            ))
        for version in self:
            version.employee_contract_count = version_counts.get(version.employee_id, 0)

    def action_open_employee_versions(self):
        self.ensure_one()
        return self.employee_id.action_open_employee_versions()

    def action_open_payslips(self):
        """Open the payslips linked to this contract."""
        self.ensure_one()
        action = super().action_open_payslips()
        action['context'] = {
            'search_default_group_by_batch': 1,
            'default_employee_id': self.employee_id.id,
            'default_version_id': self.id,
        }
        return action
