# -*- coding: utf-8 -*-
from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    x_studio_is_manager = fields.Boolean(string='Is Manager', related='employee_id.x_studio_is_manager')
