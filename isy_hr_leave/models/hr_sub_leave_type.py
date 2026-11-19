# -*- coding: utf-8 -*-
from datetime import date, timedelta

from odoo import api, fields, models, _
from odoo.tools.float_utils import float_round


class HrSubLeaveType(models.Model):
    _name = 'hr.sub.leave.type'
    _description = 'Sub Leave Type'
    _inherit = ['mail.thread']

    name = fields.Char(string='Name')
    hr_leave_type_id = fields.Many2one('hr.leave.type', string='Leave Type')
    max_days = fields.Float(string='Max Days')
    active = fields.Boolean(string='Active', default=True)
    is_personal_leave = fields.Boolean(string='Is Personal Leave', default=False)

    def get_fiscal_date(self):
        company = self.env.company
        today = fields.Date.today()
        fd = getattr(company, 'fiscalyear_last_day', False)
        fm = getattr(company, 'fiscalyear_last_month', False)
        if not fd or not fm:
            return date(today.year, 1, 1)
        try:
            month = int(fm)
            day = int(fd)
            e_fiscal_date = date(today.year, month, day)
        except ValueError:
            return date(today.year, 1, 1)
        if today >= e_fiscal_date:
            e_fiscal_date = date(today.year + 1, month, day) + timedelta(days=1)
        s_fiscal_date = date(e_fiscal_date.year - 1, month, day) + timedelta(days=1)
        return s_fiscal_date

    def _get_allocated_leaves(self):
        employee = self.env.user.employee_id
        # employee = self.env['hr.employee']._get_contextual_employee()
        allocated_leaves = self.env['hr.leave.allocation'].search([
            ('employee_id', '=', employee.id),
            ('holiday_status_id', '=', self.hr_leave_type_id.id),
            ('state', '=', 'validate'),
        ])
        return sum(allocation.number_of_days for allocation in allocated_leaves)

    def get_remaining_leaves(self):
        self.ensure_one()
        if not self.is_personal_leave:
            max_days = self._get_allocated_leaves()
        else:
            max_days = float_round(self.max_days, precision_digits=2) or 0.0
        taken_sub_leave_days = sum(
            leave.number_of_days for leave in self._taken_leave()
        )
        leave_type = self.hr_leave_type_id
        if self.max_days != leave_type.max_leaves:
            if leave_type.max_leaves < self.max_days:
                max_days = float_round(leave_type.max_leaves, precision_digits=2) or 0.0
                remaining = float_round(
                    leave_type.max_leaves - taken_sub_leave_days,
                    precision_digits=2,
                ) or 0.0
            else:
                remaining = float_round(
                    self.max_days - taken_sub_leave_days,
                    precision_digits=2,
                ) or 0.0
        else:
            remaining = float_round(
                leave_type.virtual_remaining_leaves,
                precision_digits=2,
            ) or 0.0
        return (max(max_days, 0.0), max(remaining, 0.0))

    def _taken_leave(self):
        employee = self.env.user.employee_id
        s_fiscal_date = self.get_fiscal_date()
        domain = [
            ('employee_id', '=', employee.id),
            ('holiday_status_id', '=', self.hr_leave_type_id.id),
            ('state', 'in', ['validate', 'validate1', 'confirm']),
            ('date_from', '>', s_fiscal_date),
        ]
        if self.is_personal_leave:
            domain.append(('sub_leave_type_id', '=', self.id))
        return self.env['hr.leave'].search(domain)

    @api.depends(
        'name',
        'hr_leave_type_id.requires_allocation',
        'hr_leave_type_id.virtual_remaining_leaves',
        'hr_leave_type_id.max_leaves',
        'hr_leave_type_id.request_unit',
    )
    @api.depends_context(
        'sub_leave_type_display_name',
        'holiday_status_display_name',
        'employee_id',
        'from_manager_leave_form',
    )
    def _compute_display_name(self):
        for record in self:
            name = record.name or ''
            leave_type = record.hr_leave_type_id
            show_remaining = (
                self.env.context.get('sub_leave_type_display_name', True)
                and self.env.context.get('employee_id')
            )
            if (
                show_remaining
                and leave_type
                and leave_type.requires_allocation
                and not self.env.context.get('from_manager_leave_form')
            ):
                values = record.get_remaining_leaves()
                suffix = _(' hours') if leave_type.request_unit == 'hour' else _(' days')
                name = (
                    f"{name} ({_('%g remaining out of %g') % (values[1], values[0])}{suffix})"
                )
            record.display_name = name
