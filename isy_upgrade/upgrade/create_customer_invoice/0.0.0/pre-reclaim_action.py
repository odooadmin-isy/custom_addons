# -*- coding: utf-8 -*-


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import prepare_create_customer_invoice

    prepare_create_customer_invoice(cr)
