# -*- coding: utf-8 -*-

from odoo import models


class HrLeave(models.Model):
    _inherit = 'hr.leave'

    def _get_responsible_for_approval(self):
        self.ensure_one()
        user = self.employee_id.user_id
        if user and user.portal_employee_leave:
            return user
        return super()._get_responsible_for_approval()
