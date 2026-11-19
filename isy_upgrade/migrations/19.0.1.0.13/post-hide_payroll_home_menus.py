# -*- coding: utf-8 -*-


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import hide_orphan_payroll_home_menus

    hide_orphan_payroll_home_menus(cr)
