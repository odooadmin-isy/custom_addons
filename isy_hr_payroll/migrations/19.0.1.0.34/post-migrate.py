# -*- coding: utf-8 -*-


def migrate(cr, version):
    """Pay runs stored as Ready must follow payslips that are already done or paid."""
    from odoo import api, SUPERUSER_ID

    env = api.Environment(cr, SUPERUSER_ID, {})
    runs = env['hr.payslip.run'].search([])
    runs._compute_state()
