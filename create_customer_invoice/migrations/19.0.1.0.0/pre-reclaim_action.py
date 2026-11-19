# -*- coding: utf-8 -*-
"""Drop leftover v17 window action so xmlid can become ir.actions.server."""


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import reclaim_xmlid

    reclaim_xmlid(
        cr,
        'create_customer_invoice',
        'action_create_invoice',
        expected_model='ir.actions.server',
    )
