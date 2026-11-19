# -*- coding: utf-8 -*-
"""Patch journal_sequence account domains before its views are validated."""


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import (
        patch_journal_sequence_account_domains,
        skip_replaced_paid_modules,
    )

    skip_replaced_paid_modules(cr)
    patch_journal_sequence_account_domains()
