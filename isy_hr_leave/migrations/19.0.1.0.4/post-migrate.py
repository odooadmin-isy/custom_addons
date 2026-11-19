# -*- coding: utf-8 -*-
from odoo.addons.isy_hr_leave.hooks import merge_leave_validation_group


def migrate(cr, version):
    merge_leave_validation_group(cr)
