# -*- coding: utf-8 -*-
from lxml import etree

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import date_utils


class HolidaysRequest(models.Model):
    _inherit = 'hr.leave'

    sequence_id = fields.Char(string='Sequence', readonly=True, default='New', copy=False)
    x_studio_approver_2 = fields.Many2one('hr.employee', string='Approver',
                                related='employee_id.parent_id', store=True)
    x_studio_attachment = fields.Binary(string='Attachment', attachment=True)
    x_studio_attachment_filename = fields.Char(string='Attachment Filename')
    x_studio_reason_for_refusal = fields.Text(string='Reason for Refusal')
    x_studio_status = fields.Char(string='Status')

    leave_balance = fields.Float(string="Leave Balance", store=True)
    current_personal_balance = fields.Float(
        string="Sick Leave", compute='compute_current_leave_balance')

    sub_leave_type_id = fields.Many2one('hr.sub.leave.type', string='Sub Leave Type', readonly=True)
    check_sub_leave_type = fields.Boolean(string='Check Sub Leave Type', default=False)
    valid_sub_leave_type_ids = fields.Many2many(
        'hr.sub.leave.type',
        compute='_compute_sub_leave_type_id',
        string='Valid Sub Leave Types', store=True
    )

    # v19 computes these and hides the checkbox. Keep them editable, as in v17:
    # the leave type only turns them off when that type does not allow them.
    request_unit_half = fields.Boolean(readonly=False)
    request_unit_hours = fields.Boolean(readonly=False)

    #Override fields
    first_approver_id = fields.Many2one(
        'hr.employee', string='First Approval', readonly=True, copy=False,
        related='employee_id.parent_id', store=True)
    second_approver_id = fields.Many2one(
        'hr.employee', string='Second Approval', readonly=True, copy=False,
        compute='_compute_second_approver_id', store=True
        )

    @api.depends('employee_id')
    def _compute_second_approver_id(self):
        director_id = self.env['ir.config_parameter'].sudo().get_param('isy.director')
        director_employee = self.env['hr.employee']
        if director_id:
            director_employee = self.env['hr.employee'].sudo().search(
                [('user_id', '=', int(director_id))], limit=1)

        for holiday in self:
            holiday.second_approver_id = director_employee

    @api.model_create_multi
    def create(self, vals_list):
        Seq = self.env['ir.sequence'].sudo()
        for vals in vals_list:
            if not vals.get('sequence_id') or vals.get('sequence_id') == 'New':
                vals['sequence_id'] = Seq.next_by_code('leave_seq')

            obj_leave_type = self.env['hr.leave.type'].browse(vals.get('holiday_status_id'))
            obj_employee = self.env['hr.employee'].sudo().browse(vals.get('employee_id'))
            if obj_employee.user_id.login != self._get_director_mail() and not obj_employee.parent_id:
                raise UserError(
                    "%s doesn't have Supervisor in the system. Please contact to Ei Pan Phyu<ephyu@isyedu.org>."
                    % (obj_employee.name))
            if obj_leave_type.accumulated_leave and obj_employee.unpaid_accumulated_leave > 0:
                raise ValidationError(_("Please take Unpaid Accumulated Leave Type First."))
            if not vals.get('name'):
                raise ValidationError(_("Please enter the reason for request."))
            self._align_half_day_period(vals)

        return super(HolidaysRequest, self.with_context(
            mail_create_nolog=True, mail_create_nosubscribe=True)).create(vals_list)

    @api.model
    def get_view(self, view_id=None, view_type='form', **options):
        result = super().get_view(view_id, view_type, **options)
        doc = etree.XML(result['arch'])
        holiday_status_id = self.env['hr.leave.type'].search(
            [('name', 'ilike', 'Sick'), ('active', '=', True)],
            limit=1, order='id desc')
        current_personal_balance = doc.xpath("//field[@name='current_personal_balance']")
        if holiday_status_id and current_personal_balance:
            current_personal_balance[0].set("string", holiday_status_id.name)
        result['arch'] = etree.tostring(doc, encoding='unicode')
        return result

    @api.depends('employee_id', 'holiday_status_id')
    def compute_current_leave_balance(self):
        for rec in self:
            holiday_status_id = self.env['hr.leave.type'].search(
                [('name', 'ilike', 'Sick'), ('active', '=', True)],
                limit=1, order='id desc')
            if rec.employee_id and holiday_status_id:
                allocation_records = self.env['hr.leave.allocation'].search([
                    ('employee_id', '=', rec.employee_id.id),
                    ('holiday_status_id', '=', holiday_status_id.id),
                    ('state', '=', 'validate')
                ])
                total_allocated = sum(allocation.number_of_days for allocation in allocation_records)
                leave_records = self.env['hr.leave'].search([
                    ('employee_id', '=', rec.employee_id.id),
                    ('holiday_status_id', '=', holiday_status_id.id),
                    ('state', '=', 'validate')
                ])
                total_taken = sum(leave.number_of_days for leave in leave_records)
                rec.current_personal_balance = total_allocated - total_taken
            else:
                rec.current_personal_balance = 0

    @api.depends('holiday_status_id', 'employee_id')
    def _compute_sub_leave_type_id(self):
        for rec in self:
            subtypeids = []
            sub_leave_type_ids = rec.env['hr.sub.leave.type'].search(
                [('hr_leave_type_id', '=', rec.holiday_status_id.id)])
            if rec.holiday_status_id and rec.employee_id:
                for sub_leave_type_id in sub_leave_type_ids:
                    if sub_leave_type_id.is_personal_leave:
                        if sub_leave_type_id.hr_leave_type_id.max_leaves > sub_leave_type_id.max_days:
                            subtypeids.append(sub_leave_type_id.id)
                    else:
                        subtypeids.append(sub_leave_type_id.id)
            rec.valid_sub_leave_type_ids = subtypeids

    def _get_check_sub_leave_type(self):
        sub_leave_type_id = self.env['hr.sub.leave.type'].search(
            [('hr_leave_type_id', '=', self.holiday_status_id.id)])
        if sub_leave_type_id:
            return True
        return False

    @api.depends('holiday_status_id', 'leave_type_request_unit', 'request_unit_hours')
    def _compute_request_unit_half(self):
        for holiday in self:
            if (
                holiday.holiday_status_id
                and holiday.leave_type_request_unit not in ('half_day', 'hour')
            ) or holiday.request_unit_hours:
                holiday.request_unit_half = False

    @api.depends('holiday_status_id', 'leave_type_request_unit', 'request_unit_half')
    def _compute_request_unit_hours(self):
        for holiday in self:
            if (
                holiday.holiday_status_id
                and holiday.leave_type_request_unit != 'hour'
            ) or holiday.request_unit_half:
                holiday.request_unit_hours = False

    def write(self, vals):
        if 'request_unit_half' in vals or 'request_date_from_period' in vals:
            for leave in self:
                values = dict(vals)
                self._align_half_day_period(values, leave)
                super(HolidaysRequest, leave).write(values)
            return True
        return super().write(vals)

    @api.model
    def _align_half_day_period(self, vals, leave=None):
        """A half day is one period. The end period follows the start period."""
        half = vals.get('request_unit_half')
        if half is None and leave is not None:
            half = leave.request_unit_half
        if not half:
            return
        period = vals.get('request_date_from_period')
        if not period and leave is not None:
            period = leave.request_date_from_period
        vals['request_date_to_period'] = period or 'am'

    @api.onchange('request_unit_half', 'request_date_from_period')
    def _onchange_half_day_period(self):
        if self.request_unit_half:
            self.request_date_to_period = self.request_date_from_period or 'am'

    @api.onchange('holiday_status_id')
    def _onchange_holiday_status_id(self):
        self.sub_leave_type_id = False
        self.check_sub_leave_type = self._get_check_sub_leave_type()
        if self.holiday_status_id.requires_allocation:
            self.leave_balance = self.holiday_status_id.virtual_remaining_leaves
        elif self.holiday_status_id.accumulated_leave:
            self.leave_balance = self.employee_id.accumulated_leave
        elif self.holiday_status_id.unpaid_accumulated_leave:
            self.leave_balance = self.employee_id.unpaid_accumulated_leave
        else:
            self.leave_balance = self.holiday_status_id.virtual_remaining_leaves

    def _get_director_mail(self):
        return self.env['ir.config_parameter'].sudo().get_param(
            'isy.director_email', 'director@isyedu.org')

    def activity_update(self):
        return True

    @api.constrains('state', 'number_of_days', 'holiday_status_id')
    def _check_holidays(self):
        remaining_leave_map = {}
        for holiday in self:
            if not holiday.employee_id or not holiday.holiday_status_id:
                continue

            remaining_leave_map = holiday._get_remaining_leave_for_employees(
                holiday.employee_id, holiday.holiday_status_id)
            if not holiday.holiday_status_id.requires_allocation:
                if holiday.holiday_status_id.accumulated_leave and holiday.employee_id.accumulated_leave <= 0:
                    raise ValidationError(_('The number of remaining time off is not sufficient for this time off type.'))
                elif holiday.holiday_status_id.unpaid_accumulated_leave and holiday.employee_id.unpaid_accumulated_leave <= 0:
                    raise ValidationError(_('The number of remaining time off is not sufficient for this time off type.'))
                else:
                    continue

            if holiday.state == 'validate':
                continue
            if holiday.employee_id:
                remaining_leaves = remaining_leave_map.get(holiday.employee_id.id, 0)
                if remaining_leaves < holiday.number_of_days:
                    raise ValidationError(_('The number of remaining time off is not sufficient for this time off type.\n'
                                            'Please also check the time off waiting for validation.'))
            else:
                unallocated_employees = []
                for employee in holiday.employee_id:
                    remaining_leaves = remaining_leave_map.get(employee.id, 0)
                    if remaining_leaves < holiday.number_of_days:
                        unallocated_employees.append(employee.name)
                if unallocated_employees:
                    raise ValidationError(_('The number of remaining time off is not sufficient for this time off type.\n'
                                            'Please also check the time off waiting for validation.') +
                                        _('The employees that lack allocation days are:\n%s' % (', '.join(unallocated_employees))))

    def _check_accumulated_leave(self, employee, holiday_status):
        employee_obj = self.env['hr.employee'].search([('id', '=', employee.id)])
        if not holiday_status.requires_allocation and holiday_status.unpaid_accumulated_leave:
            if (employee_obj.accumulated_leave + employee_obj.unpaid_accumulated_leave) - self.number_of_days < 0:
                raise ValidationError(_('The number of remaining time off is not sufficient for this time off type.'))

    def _get_remaining_leave_for_employees(self, employee, holiday_status):
        self._check_accumulated_leave(employee, holiday_status)
        allocations = self.env['hr.leave.allocation'].search([
            ('employee_id', '=', employee.id),
            ('holiday_status_id', '=', holiday_status.id),
            ('state', '=', 'validate')
        ])
        allocated_days = sum(allocation.number_of_days for allocation in allocations)
        taken_leaves = self.env['hr.leave'].search([
            ('employee_id', '=', employee.id),
            ('holiday_status_id', '=', holiday_status.id),
            ('state', '=', 'validate')
        ])
        taken_days = sum(leave.number_of_days for leave in taken_leaves)
        remaining_leave = allocated_days - taken_days

        max_sub_leave_days = 0
        if self.check_sub_leave_type and self.sub_leave_type_id:
            max_sub_leave_days = self.sub_leave_type_id.max_days
            date_from = self.holiday_status_id.get_fiscal_date()
            taken_sub_leave_days = self.env['hr.leave'].search([
                ('employee_id', '=', employee.id),
                ('holiday_status_id', '=', holiday_status.id),
                ('state', 'in', ['validate']),
                ('sub_leave_type_id', '=', self.sub_leave_type_id.id),
                ('date_from', '>', date_from)
            ])
            taken_sub_leave_days = sum(leave.number_of_days for leave in taken_sub_leave_days)
            remaining_sub_leave_days = max_sub_leave_days - taken_sub_leave_days
            if remaining_sub_leave_days > 0 and remaining_leave <= 0:
                return {employee.id: remaining_leave}
            return {employee.id: remaining_sub_leave_days}

        return {employee.id: remaining_leave}

    def action_approve(self, check_state=True):
        if (self.employee_id.id and self.first_approver_id
                and self.first_approver_id.user_id.id != self.env.user.id
                and self.env.user.login not in (self._get_director_mail(), 'odooadmin@isyedu.org')):
            raise UserError(
                "You are not allowed to approve. %s is approver for this request."
                % (self.x_studio_approver_2.name))
        
        # self.filtered(lambda hol: hol.validation_type == 'both').write({'state': 'validate1'})
        # self.filtered(lambda hol: not hol.validation_type == 'both').action_validate()
        self.state = 'validate1'
        self.first_approver_id = self.env.user.employee_id
        if not self.env.context.get('leave_fast_create'):
            self.activity_update()
        return True

    def action_validate(self, check_state=True):
        if self.employee_id.id and self.env.user.login not in (self._get_director_mail(),'odooadmin@isyedu.org'):
            raise UserError("You are not allowed to approve it. Director is the second approver.")
        return super(HolidaysRequest, self)._action_validate(check_state=check_state)

    @api.model
    def get_leave_summary_period(self, on_date=None):
        """Fiscal year containing ``on_date``, for the leave form summary.

        The company fiscal year ends on ``fiscalyear_last_month`` /
        ``fiscalyear_last_day``. With a 30 June close, 17 Nov 2026 belongs
        to 1 Jul 2026 – 30 Jun 2027, labeled ``26-27``.
        """
        on_date = fields.Date.to_date(on_date) or fields.Date.context_today(self)
        company = self.env.company
        day = int(company.fiscalyear_last_day or 30)
        month = int(company.fiscalyear_last_month or 6)
        date_from, date_to = date_utils.get_fiscal_year(on_date, day=day, month=month)
        return {
            'date_from': fields.Date.to_string(date_from),
            'date_to': fields.Date.to_string(date_to),
            'label': '%02d-%02d' % (date_from.year % 100, date_to.year % 100),
        }
