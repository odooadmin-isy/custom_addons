# -*- coding: utf-8 -*-
###################################################################################
#    A part of OpenHRMS Project <https://www.openhrms.com>
#
#    Cybrosys Technologies Pvt. Ltd.
#    Copyright (C) 2018-TODAY Cybrosys Technologies (<https://www.cybrosys.com>).
#    Author: Jesni Banu (<https://www.cybrosys.com>)
#
#    This program is free software: you can modify
#    it under the terms of the GNU Affero General Public License (AGPL) as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
###################################################################################
from odoo import api, models


class HrLeaveAlias(models.Model):
    _inherit = 'hr.leave'

    def _action_validate(self, check_state=True):
        res = super()._action_validate(check_state)
        self._update_accumulated_leave_balances()
        return res

    def _update_accumulated_leave_balances(self):
        for holiday in self:
            employee = holiday.employee_id
            leave_type = holiday.holiday_status_id
            days = holiday.number_of_days
            if not employee or not leave_type:
                continue
            if leave_type.accumulated_leave:
                employee.accumulated_leave = employee.accumulated_leave - days
            elif leave_type.unpaid_accumulated_leave:
                unpaid = employee.unpaid_accumulated_leave
                if not leave_type.requires_allocation:
                    employee.unpaid_accumulated_leave = unpaid - days
                elif unpaid - days < 0:
                    employee.unpaid_accumulated_leave = 0
                    employee.accumulated_leave = (
                        employee.accumulated_leave - (days - unpaid)
                    )
                else:
                    employee.unpaid_accumulated_leave = unpaid - days

    @api.depends(
        'date_from',
        'date_to',
        'resource_calendar_id',
        'holiday_status_id.request_unit',
    )
    def _compute_duration(self):
        durations = self._get_durations()
        for holiday in self:
            days, hours = durations[holiday.id]
            holiday.number_of_hours = hours
            holiday.number_of_days = (
                days if holiday.request_unit_half and days == 0.5 else int(days)
            )
