# -*- coding: utf-8 -*-


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import prepare_restored_database

    prepare_restored_database(cr)
