# -*- coding: utf-8 -*-
from odoo.addons.isy_purchase.hooks import merge_purchase_groups


def migrate(cr, version):
    merge_purchase_groups(cr)
