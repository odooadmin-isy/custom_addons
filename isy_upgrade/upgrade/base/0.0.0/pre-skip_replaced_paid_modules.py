# -*- coding: utf-8 -*-
"""Uninstall paid sequence modules before they join the upgrade graph."""


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import skip_missing_addons, skip_replaced_paid_modules

    skip_replaced_paid_modules(cr)
    skip_missing_addons(cr)
