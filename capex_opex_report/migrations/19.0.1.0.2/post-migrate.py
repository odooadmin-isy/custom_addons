# -*- coding: utf-8 -*-

_GROUP_NAMES = (
    'group_budget_ccm_user_selection',
    'group_budget_ccm_user',
    'group_budget_ccm_user_capex',
    'group_budget_cosolidated_user',
)


def migrate(cr, version):
    """Drop the Extra Rights copies of the Capex/Opex groups.

    The same four groups exist twice. The capex_opex_report records have a
    privilege, so they show under ISY - Capex/Opex. The older mt_isy records
    have no privilege, so they also show under Extra Rights. Users, menus,
    and access on the old records are moved onto the category groups.
    """
    for name in _GROUP_NAMES:
        cr.execute(
            """
            SELECT old_data.res_id, new_data.res_id
              FROM ir_model_data old_data
              JOIN ir_model_data new_data
                ON new_data.module = 'capex_opex_report'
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
            UPDATE ir_model_data
               SET res_id = %s,
                   noupdate = FALSE
             WHERE module = 'mt_isy'
               AND name = %s
               AND model = 'res.groups'
            """,
            [new_id, name],
        )
        cr.execute("DELETE FROM res_groups_users_rel WHERE gid = %s", [old_id])
        cr.execute("DELETE FROM ir_ui_menu_group_rel WHERE gid = %s", [old_id])
        cr.execute("DELETE FROM res_groups WHERE id = %s", [old_id])
