# -*- coding: utf-8 -*-
"""Reassign mt_isy xmlids so existing stock records are updated, not duplicated."""

import logging

_logger = logging.getLogger(__name__)

# Local xmlids copied from mt_isy. New ids (category/privilege/user form) are omitted.
XMLIDS_FROM_MT_ISY = (
    # group
    'group_stock_report_special',
    # access
    'access_isy_internal_stock_transfer_portal',
    'access_isy_internal_stock_transfer_details_portal',
    'access_isy_stock_report_portal',
    'access_isy_stock_location_portal',
    'access_stock_auditing',
    'access_stock_auditing_closing_stock',
    'access_stock_auditing_different_stock',
    'access_isy_donated_to',
    'access_stock_mass_transfer',
    # sequences
    'seq_isy_internal_stock_transfer',
    'seq_stock_audit_closing',
    # mail templates
    'assets_reminder_inventory_opening',
    'automatic_reminder_for_schedule_return_employee',
    'automatic_reminder_for_schedule_return_student',
    'manual_reminder_for_schedule_return_',
    'stock_reserve_inventory_user_noti',
    'stock_cancel_inventory_user_noti',
    'stock_cancel_inventory_user_noti_tocheckin',
    'inventory_item_assigned',
    'inventory_item_checkout',
    # views / actions / menus
    'action_stock_mass_transfer',
    'view_stock_mass_transfer',
    'internal_stock_transfer_list',
    'internal_stock_transfer_form',
    'menu_internal_stock_transfer_action',
    'menu_internal_stock_transfer_sub',
    'menu_internal_stock_transfer',
    'internal_stock_transfer_details_list',
    'menu_internal_stock_transfer_details_action',
    'menu_internal_stock_transfer_details',
    'view_product_category_form_view',
    'product_template_only_form_view_isy',
    'isy_stock_report_search_view',
    'isy_stock_report_tree',
    'isy_stock_report_form',
    'isy_stock_report_form_show_details',
    'action_isy_stock_report',
    'menu_isy_stock_report',
    'view_stock_move_line_operation_tree_isy',
    'isy_stock_report_form_readonly',
    'different_stock_list',
    'act_different_stock',
    'stock_auditing_list',
    'stock_auditing_form',
    'action_stock_auditing',
    'menu_stock_auditing',
    'donation_view',
    'action_donation',
    'menu_donation_list',
    # portal
    'action_website_inventory_portal',
    'menu_inventory_portal',
    'action_website_inventory_schedule_return_portal',
    'menu_inventory_schedule_return_list_portal',
    'action_portal_stock_report',
    'menu_portal_stock_report',
    'stock_inventory',
    'portal_stock_inventory',
    'portal_my_stock_inventory',
    'isy_stock_report',
    'portal_isy_stock_report',
    'portal_my_isy_stock_report',
    'isy_stock_report_teacher',
    'portal_isy_stock_report_teacher',
    'portal_odoo_tutorials',
    'portal_my_isy_stock_report_teacher',
    'schedule_return_list',
    'portal_stock_inventory_transfer_details',
    'portal_my_stock_inventory_transfer_details',
    # report
    'paperformat_isy_stock_report_pdf',
    'isy_stock_report_pdf',
    'isy_stock_report_pdf_view',
    # models
    'model_internal_stock_transfer',
    'model_internal_stock_transfer_details',
    'model_isy_stock_report',
    'model_isy_donated_to',
    'model_stock_auditing',
    'model_stock_auditing_closing_stock',
    'model_stock_auditing_different_stock',
    'model_stock_mass_transfer',
)


def pre_init_hook(env):
    """Point existing mt_isy stock xmlids at isy_stock before data files load."""
    env.cr.execute(
        """
        UPDATE ir_model_data
           SET module = 'isy_stock'
         WHERE module = 'mt_isy'
           AND name = ANY(%s)
        """,
        [list(XMLIDS_FROM_MT_ISY)],
    )
    _logger.info(
        "isy_stock: reassigned %s xmlids from mt_isy",
        env.cr.rowcount,
    )
