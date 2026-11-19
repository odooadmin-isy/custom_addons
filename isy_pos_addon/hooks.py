# -*- coding: utf-8 -*-
"""Ensure POS config columns exist before Settings reads pos.config."""

import logging

_logger = logging.getLogger(__name__)

_POS_CONFIG_COLUMNS = (
    ('show_product_price', 'BOOLEAN DEFAULT TRUE'),
    ('show_closing_cash_count', 'BOOLEAN DEFAULT TRUE'),
)


def _column_exists(cr, table, column):
    cr.execute(
        """
        SELECT 1
          FROM information_schema.columns
         WHERE table_schema = current_schema()
           AND table_name = %s
           AND column_name = %s
        """,
        (table, column),
    )
    return bool(cr.fetchone())


def ensure_pos_config_columns(cr):
    cr.execute(
        """
        SELECT 1
          FROM information_schema.tables
         WHERE table_schema = current_schema()
           AND table_name = 'pos_config'
        """
    )
    if not cr.fetchone():
        return
    added = []
    for column, definition in _POS_CONFIG_COLUMNS:
        if _column_exists(cr, 'pos_config', column):
            continue
        cr.execute(
            'ALTER TABLE pos_config ADD COLUMN "%s" %s' % (column, definition)
        )
        added.append(column)
    if added:
        _logger.info("isy_pos_addon: added pos_config column(s) %s", added)


def pre_init_hook(env):
    ensure_pos_config_columns(env.cr)
