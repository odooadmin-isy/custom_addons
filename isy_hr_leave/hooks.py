# -*- coding: utf-8 -*-
"""Align leftover Studio columns on hr.leave with the v19 Python fields."""

import logging

_logger = logging.getLogger(__name__)

# Studio Many2one leftovers that are now non-relational in Python.
_NON_RELATIONAL_STUDIO_COLUMNS = (
    'x_studio_md_1',
    'x_studio_justification',
    'x_studio_attachment',
    'x_studio_attachment_filename',
    'x_studio_reason_for_refusal',
    'x_studio_status',
    'sequence_id',
)


def _quote_ident(name):
    return '"%s"' % name.replace('"', '')


def _table_exists(cr, table):
    cr.execute(
        """
        SELECT 1
          FROM information_schema.tables
         WHERE table_name = %s
        """,
        [table],
    )
    return bool(cr.fetchone())


def _column_udt(cr, table, column):
    cr.execute(
        """
        SELECT udt_name
          FROM information_schema.columns
         WHERE table_name = %s
           AND column_name = %s
        """,
        [table, column],
    )
    row = cr.fetchone()
    return row[0] if row else None


def _drop_fks(cr, table, columns):
    cr.execute(
        """
        SELECT con.conname
          FROM pg_constraint con
          JOIN pg_class rel ON rel.oid = con.conrelid
          JOIN pg_attribute att ON att.attrelid = rel.oid AND att.attnum = ANY (con.conkey)
         WHERE rel.relname = %s
           AND con.contype = 'f'
           AND att.attname = ANY(%s)
        """,
        [table, list(columns)],
    )
    for (conname,) in cr.fetchall():
        cr.execute(
            "ALTER TABLE %s DROP CONSTRAINT IF EXISTS %s"
            % (_quote_ident(table), _quote_ident(conname))
        )
        _logger.info("Dropped leftover Studio FK %s on %s", conname, table)


def drop_varchar_department_column(cr):
    if not _table_exists(cr, 'hr_leave'):
        return
    udt = _column_udt(cr, 'hr_leave', 'x_studio_department_2')
    if not udt or udt in ('int4', 'int8'):
        return
    _drop_fks(cr, 'hr_leave', ['x_studio_department_2'])
    cr.execute("ALTER TABLE hr_leave DROP COLUMN x_studio_department_2")
    _logger.info(
        "Dropped varchar hr_leave.x_studio_department_2; "
        "it will be recreated as Many2one from employee department"
    )


def convert_md_flag_column(cr):
    udt = _column_udt(cr, 'hr_leave', 'x_studio_md_1')
    if udt in ('int2', 'int4', 'int8'):
        cr.execute("""
            ALTER TABLE hr_leave
                ALTER COLUMN x_studio_md_1 DROP DEFAULT,
                ALTER COLUMN x_studio_md_1 TYPE boolean
                    USING (COALESCE(x_studio_md_1, 0) <> 0)
        """)
        _logger.info("Converted hr_leave.x_studio_md_1 from integer to boolean")


def clear_orphan_approver_ids(cr):
    """Studio stored hr.employee ids on x_studio_approver_2, not res.users."""
    if _column_udt(cr, 'hr_leave', 'x_studio_approver_2') not in ('int4', 'int8'):
        return
    _drop_fks(cr, 'hr_leave', ['x_studio_approver_2'])
    cr.execute("""
        UPDATE hr_leave
           SET x_studio_approver_2 = NULL
         WHERE x_studio_approver_2 IS NOT NULL
           AND NOT EXISTS (
                SELECT 1 FROM hr_employee e
                 WHERE e.id = hr_leave.x_studio_approver_2
           )
    """)
    if cr.rowcount:
        _logger.info("Cleared %s orphaned x_studio_approver_2 values", cr.rowcount)
    cr.execute("""
        UPDATE ir_model_fields
           SET ttype = 'many2one',
               relation = 'hr.employee',
               relation_field = NULL
         WHERE model = 'hr.leave'
           AND name = 'x_studio_approver_2'
    """)


def prepare_hr_leave_studio_columns(cr):
    if not _table_exists(cr, 'hr_leave'):
        return

    _drop_fks(cr, 'hr_leave', _NON_RELATIONAL_STUDIO_COLUMNS)
    drop_varchar_department_column(cr)
    convert_md_flag_column(cr)
    clear_orphan_approver_ids(cr)

    cr.execute("""
        UPDATE ir_model_fields
           SET ttype = 'boolean',
               relation = NULL,
               relation_field = NULL
         WHERE model = 'hr.leave'
           AND state = 'manual'
           AND name IN ('x_studio_md_1', 'x_studio_field_Bg0Fe')
    """)


def pre_init_hook(env):
    prepare_hr_leave_studio_columns(env.cr)


def merge_leave_validation_group(cr):
    """Drop the Extra Rights copy of Leave Validation.

    A restored database still has isy_custom.leave_validation, which has no
    privilege, so it shows under Extra Rights. isy_hr_leave creates the same
    group under ISY HR Leave. Users, menus, the implied Time Off
    Administrator right, and record rules are moved onto that group.
    """
    cr.execute(
        """
        SELECT old_data.res_id, new_data.res_id
          FROM ir_model_data old_data
          JOIN ir_model_data new_data
            ON new_data.module = 'isy_hr_leave'
           AND new_data.name = 'group_isy_leave_validation'
           AND new_data.model = 'res.groups'
         WHERE old_data.module = 'isy_custom'
           AND old_data.name = 'leave_validation'
           AND old_data.model = 'res.groups'
        """
    )
    row = cr.fetchone()
    if not row or row[0] == row[1]:
        return
    old_id, new_id = row
    _logger.info(
        "isy_hr_leave: merging Leave Validation group %s into %s",
        old_id, new_id,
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
        """
        INSERT INTO res_groups_implied_rel (gid, hid)
        SELECT %s, rel.hid
          FROM res_groups_implied_rel rel
         WHERE rel.gid = %s
           AND NOT EXISTS (
                SELECT 1 FROM res_groups_implied_rel already
                 WHERE already.gid = %s AND already.hid = rel.hid
           )
        """,
        [new_id, old_id, new_id],
    )
    cr.execute(
        """
        INSERT INTO res_groups_implied_rel (gid, hid)
        SELECT rel.gid, %s
          FROM res_groups_implied_rel rel
         WHERE rel.hid = %s
           AND rel.gid <> %s
           AND NOT EXISTS (
                SELECT 1 FROM res_groups_implied_rel already
                 WHERE already.gid = rel.gid AND already.hid = %s
           )
        """,
        [new_id, old_id, new_id, new_id],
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
    cr.execute("DELETE FROM rule_group_rel WHERE group_id = %s", [old_id])
    cr.execute(
        """
        UPDATE ir_model_data
           SET res_id = %s,
               noupdate = FALSE
         WHERE module = 'isy_custom'
           AND name = 'leave_validation'
           AND model = 'res.groups'
        """,
        [new_id],
    )
    cr.execute("DELETE FROM res_groups WHERE id = %s", [old_id])


def post_init_hook(env):
    merge_leave_validation_group(env.cr)
