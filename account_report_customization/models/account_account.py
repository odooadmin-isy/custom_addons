# -*- coding: utf-8 -*-
from odoo import fields, models


class AccountAccount(models.Model):
    _inherit = 'account.account'

    # v19 core computes group_id from the code prefix and does not store it.
    # Field overrides keep the parent compute unless it is cleared. These
    # groups are chosen on the account and have no prefix, so the compute
    # shows a blank Group. Keep the value that was stored on the account.
    group_id = fields.Many2one(
        'account.group',
        string='Group',
        compute=None,
        store=True,
        readonly=False,
        index=True,
        help='Reporting group for this account.',
    )
