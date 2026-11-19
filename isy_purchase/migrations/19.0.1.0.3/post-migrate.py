# -*- coding: utf-8 -*-
from odoo.addons.isy_purchase.hooks import merge_purchase_groups


def migrate(cr, version):
    # 19.0.1.0.2 does not run when isy_purchase is installed for the first
    # time. This reruns the merge for a database that was already upgraded
    # to 19.0.1.0.2 before the install hook existed.
    merge_purchase_groups(cr)
