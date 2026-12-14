# -*- coding: utf-8 -*-
"""Recompute stored practical amounts from posted journal items."""

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    budgets = env['budgetextension.budget'].search([])
    if not budgets:
        return
    budgets._mark_practical_to_recompute()
    budgets.flush_recordset()
    _logger.info("Recomputed practical amounts on %s budget rows", len(budgets))
