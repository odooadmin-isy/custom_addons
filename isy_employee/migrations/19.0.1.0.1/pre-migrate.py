# -*- coding: utf-8 -*-
from odoo.addons.isy_employee.hooks import reassign_xmlids, retire_old_employee_modules


def migrate(cr, installed_version):
    reassign_xmlids(cr)
    retire_old_employee_modules(cr)
