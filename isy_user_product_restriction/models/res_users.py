# -*- coding: utf-8 -*-

import logging

from odoo import models, fields, api

_logger = logging.getLogger(__name__)

class ResUsers(models.Model):
    _inherit = 'res.users'

    user_product_ids = fields.Many2many(
        'product.template',
        'product_user_rel',
        'user_id',
        'product_id',
        string='Allowed Products'
    )

    @api.model
    def create(self, vals):
        user = super().create(vals)
        user._update_product_restriction_rules()
        return user

    def write(self, vals):
        res = super().write(vals)
        if 'user_product_ids' in vals:
            self._update_product_restriction_rules()
        return res

    def _update_product_restriction_rules(self):
        """Refresh record rule evaluation safely across v17/18/19."""
        # Clear ir.rule caches (method name varies by version)
        ir_rule = self.env['ir.rule']
        for meth in ('_clear_cache', 'clear_caches', '_invalidate_cache'):
            if hasattr(ir_rule, meth):
                getattr(ir_rule, meth)()
                break

        # As a broad, safe fallback (not strictly required, but harmless)
        # and available on modern versions:
        try:
            self.env.invalidate_all()
        except Exception:
            pass

        _logger.info("✅ Product restrictions refreshed for users: %s", self.ids)
