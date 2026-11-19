# -*- coding: utf-8 -*-


def migrate(cr, version):
    from odoo.addons.accounting_budget_extension_V7 import hooks

    hooks.migrate_budget_grouping_data(cr)
