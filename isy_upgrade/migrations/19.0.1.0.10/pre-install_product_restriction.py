# -*- coding: utf-8 -*-


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import ensure_isy_user_product_restriction

    ensure_isy_user_product_restriction(cr)
