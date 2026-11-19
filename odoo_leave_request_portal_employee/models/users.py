# -*- coding: utf-8 -*-

from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    portal_employee_leave = fields.Boolean(
        string='Portal Employee Leave',
        copy=True,
        default=False,
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ['portal_employee_leave']

    def _is_portal(self):
        self.ensure_one()
        return not self.sudo().portal_employee_leave and self.has_group('base.group_portal')

    def _is_internal(self):
        self.ensure_one()
        return self.sudo().portal_employee_leave or super()._is_internal()
