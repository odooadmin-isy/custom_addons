# -*- coding: utf-8 -*-
from datetime import datetime, timedelta

from odoo import api, fields, models, _
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT, float_round


class HrLeaveType(models.Model):
    _inherit = 'hr.leave.type'

    validate_vacation = fields.Boolean(string="Apply Validation For Vacation (?)", default=False)
    leave_validation_type = fields.Selection([
        ('no_validation', 'No Validation'),
        ('hr', 'By Time Off Officer'),
        ('manager', "By Employee's Approver"),
        ('both', "Supervisor and Director")], default='both', string='Approval')
    order = fields.Integer(string='Order')

    def get_fiscal_date(self):
        fd = self.env.company.fiscalyear_last_day
        fm = self.env.company.fiscalyear_last_month
        now = datetime.now()
        e_fiscal_date = datetime.strptime(
            "%s-%s-%s" % (now.year, fm, fd),
            DEFAULT_SERVER_DATE_FORMAT
        )
        if now >= e_fiscal_date:
            e_fiscal_date = datetime.strptime(
                "%s-%s-%s" % (now.year + 1, fm, fd),
                DEFAULT_SERVER_DATE_FORMAT
            ) + timedelta(days=1)
        s_fiscal_date = datetime.strptime(
            "%s-%s-%s" % (e_fiscal_date.year - 1, fm, fd),
            DEFAULT_SERVER_DATE_FORMAT
        ) + timedelta(days=1)
        return str(s_fiscal_date)

    @api.depends('requires_allocation', 'virtual_remaining_leaves', 'max_leaves', 'request_unit')
    @api.depends_context('holiday_status_display_name', 'employee_id', 'from_manager_leave_form')
    def _compute_display_name(self):
        if not self.requested_display_name():
            return super()._compute_display_name()
        for record in self:
            name = record.name
            employee = self.env['hr.employee']._get_contextual_employee()
            if record.requires_allocation and not self.env.context.get('from_manager_leave_form'):
                remaining_time = float_round(record.virtual_remaining_leaves, precision_digits=2) or 0.0
                maximum = float_round(record.max_leaves, precision_digits=2) or 0.0
                suffix = _(' hours') if record.request_unit == 'hour' else _(' days')
                name = "%s (%s)%s" % (
                    name,
                    _('%g remaining out of %g') % (remaining_time, maximum),
                    suffix,
                )
            elif employee and record.accumulated_leave:
                s_fiscal_date = self.get_fiscal_date()
                max_leaves = self.env['hr.leave'].search([
                    ('employee_id', '=', employee.id),
                    ('holiday_status_id', '=', record.id),
                    ('date_from', '>', s_fiscal_date),
                ]).mapped('leave_balance') or [employee.accumulated_leave]
                max_leaves = max(max_leaves) or 0
                suffix = _(' hours') if record.request_unit == 'hour' else _(' days')
                name = "%s (%s)%s" % (
                    name,
                    _('%g remaining out of %g') % (
                        float_round(employee.accumulated_leave, precision_digits=2) or 0.0,
                        float_round(max_leaves, precision_digits=2) or 0.0,
                    ),
                    suffix,
                )
            elif employee and record.unpaid_accumulated_leave:
                s_fiscal_date = self.get_fiscal_date()
                max_leaves = self.env['hr.leave'].search([
                    ('employee_id', '=', employee.id),
                    ('holiday_status_id', '=', record.id),
                    ('date_from', '>', s_fiscal_date),
                ]).mapped('leave_balance') or [employee.unpaid_accumulated_leave]
                max_leaves = max(max_leaves) or 0
                suffix = _(' hours') if record.request_unit == 'hour' else _(' days')
                name = "%s (%s)%s" % (
                    name,
                    _('%g remaining out of %g') % (
                        float_round(employee.unpaid_accumulated_leave, precision_digits=2) or 0.0,
                        float_round(max_leaves, precision_digits=2) or 0.0,
                    ),
                    suffix,
                )
            record.display_name = name

    @api.model
    def _model_sorting_key(self, leave_type):
        remaining = leave_type.virtual_remaining_leaves > 0
        taken = leave_type.leaves_taken > 0
        return (
            leave_type.order,
            not leave_type.employee_requests and remaining,
            leave_type.employee_requests and remaining,
            taken,
        )

    @api.model
    def _search(self, domain, offset=0, limit=None, order=None, *,
                active_test=True, bypass_access=False):
        employee = self.env['hr.employee']._get_contextual_employee()
        if order == self._order and employee:
            leaves = self.browse(super()._search(
                domain, active_test=active_test, bypass_access=bypass_access,
            ))
            leaves = leaves.sorted(key=self._model_sorting_key)
            leaves = leaves[offset:(offset + limit) if limit else None]
            return leaves._as_query()
        return super()._search(
            domain, offset, limit, order or 'order asc',
            active_test=active_test, bypass_access=bypass_access,
        )
