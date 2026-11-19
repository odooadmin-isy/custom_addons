# -*- coding: utf-8 -*-


def migrate(cr, version):
    from odoo.addons.isy_pos_addon.hooks import ensure_pos_config_columns

    ensure_pos_config_columns(cr)
