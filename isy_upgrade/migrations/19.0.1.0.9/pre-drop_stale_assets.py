# -*- coding: utf-8 -*-
"""Drop ir.asset rows for addons that are skipped or whose files are gone."""


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import drop_stale_ir_assets

    drop_stale_ir_assets(cr)
