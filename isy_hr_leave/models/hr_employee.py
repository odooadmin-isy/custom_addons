# -*- coding: utf-8 -*-
from odoo import api, models, _


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    def action_time_off_dashboard(self):
        return {
            'name': _('Time Off Dashboard'),
            'type': 'ir.actions.act_window',
            'res_model': 'hr.leave',
            'views': [
                [self.env.ref('hr_holidays.hr_leave_employee_view_dashboard').id, 'calendar'],
                [self.env.ref('isy_hr_leave.hr_leave_tree_dashboard').id, 'list'],
            ],
            'domain': [('employee_id', 'in', self.ids)],
            'context': {
                'employee_id': self.ids,
                'search_default_group_type': 1,
            },
        }
