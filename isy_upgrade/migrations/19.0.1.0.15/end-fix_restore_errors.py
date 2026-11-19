# -*- coding: utf-8 -*-
"""Re-apply after every module's XML has loaded.

pos_restrict's data file does not set active, but a fresh create during
this upgrade would turn the product rules back on. mt_isy may also still
be skipped if a dependency failed to install; its leftover assets must
not be served.
"""


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import (
        deactivate_pos_product_rules,
        drop_unloaded_mt_isy_assets,
    )

    deactivate_pos_product_rules(cr)
    drop_unloaded_mt_isy_assets(cr)
