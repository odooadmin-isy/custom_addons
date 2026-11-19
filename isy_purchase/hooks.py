# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)

_GROUP_NAMES = (
    'group_po_cancel_user',
    'group_po_first_checker',
    'group_po_checker',
    'group_po_approver',
    'group_po_special_approver',
)


def merge_purchase_groups(cr):
    """Drop the Extra Rights copies of the ISY Purchase groups.

    The same groups exist twice after a restored database is upgraded.
    isy_purchase is installed as a new module, so its version migration
    does not run. The isy_purchase records have a privilege and show under
    ISY Purchase. The older mt_isy records have no privilege and also show
    under Extra Rights. Users on the old records are moved onto the
    category groups.
    """
    for name in _GROUP_NAMES:
        cr.execute(
            """
            SELECT old_data.res_id, new_data.res_id
              FROM ir_model_data old_data
              JOIN ir_model_data new_data
                ON new_data.module = 'isy_purchase'
               AND new_data.name = old_data.name
               AND new_data.model = 'res.groups'
             WHERE old_data.module = 'mt_isy'
               AND old_data.name = %s
               AND old_data.model = 'res.groups'
            """,
            [name],
        )
        row = cr.fetchone()
        if not row or row[0] == row[1]:
            continue
        old_id, new_id = row
        _logger.info(
            "isy_purchase: merging group %s from res.groups %s into %s",
            name, old_id, new_id,
        )
        cr.execute(
            """
            INSERT INTO res_groups_users_rel (gid, uid)
            SELECT %s, rel.uid
              FROM res_groups_users_rel rel
             WHERE rel.gid = %s
               AND NOT EXISTS (
                    SELECT 1 FROM res_groups_users_rel already
                     WHERE already.gid = %s AND already.uid = rel.uid
               )
            """,
            [new_id, old_id, new_id],
        )
        cr.execute(
            """
            INSERT INTO ir_ui_menu_group_rel (menu_id, gid)
            SELECT rel.menu_id, %s
              FROM ir_ui_menu_group_rel rel
             WHERE rel.gid = %s
               AND NOT EXISTS (
                    SELECT 1 FROM ir_ui_menu_group_rel already
                     WHERE already.menu_id = rel.menu_id AND already.gid = %s
               )
            """,
            [new_id, old_id, new_id],
        )
        cr.execute(
            "UPDATE ir_model_access SET group_id = %s WHERE group_id = %s",
            [new_id, old_id],
        )
        cr.execute(
            """
            UPDATE rule_group_rel rel
               SET group_id = %s
             WHERE rel.group_id = %s
               AND NOT EXISTS (
                    SELECT 1 FROM rule_group_rel already
                     WHERE already.rule_group_id = rel.rule_group_id
                       AND already.group_id = %s
               )
            """,
            [new_id, old_id, new_id],
        )
        cr.execute(
            "DELETE FROM rule_group_rel WHERE group_id = %s",
            [old_id],
        )
        cr.execute(
            """
            UPDATE ir_model_data
               SET res_id = %s,
                   noupdate = FALSE
             WHERE module = 'mt_isy'
               AND name = %s
               AND model = 'res.groups'
            """,
            [new_id, name],
        )
        cr.execute("DELETE FROM res_groups WHERE id = %s", [old_id])


def post_init_hook(env):
    merge_purchase_groups(env.cr)
