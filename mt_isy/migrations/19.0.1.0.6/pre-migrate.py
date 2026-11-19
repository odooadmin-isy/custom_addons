# -*- coding: utf-8 -*-


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import ensure_mt_isy_depends

    ensure_mt_isy_depends(cr)
