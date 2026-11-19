# -*- coding: utf-8 -*-
"""Run before access_restriction_by_ip XML loads. Does not edit that addon."""


def migrate(cr, version):
    from odoo.addons.isy_upgrade.hooks import prepare_access_restriction_by_ip

    prepare_access_restriction_by_ip(cr)
