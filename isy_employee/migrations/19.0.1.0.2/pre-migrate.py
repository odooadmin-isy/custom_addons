# -*- coding: utf-8 -*-
from odoo.addons.isy_employee.hooks import restore_salary_xmlids


def migrate(cr, installed_version):
    restore_salary_xmlids(cr)
