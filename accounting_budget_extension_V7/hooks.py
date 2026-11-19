# -*- coding: utf-8 -*-
"""Upgrade leftovers from Studio grouping (x_grouping / x_studio_group)."""

import logging

_logger = logging.getLogger(__name__)

_STUDIO_GROUP_FIELDS = ('x_studio_group', 'x_studio_field_L2tVT')


def _table_exists(cr, table):
    cr.execute(
        """
        SELECT 1
          FROM information_schema.tables
         WHERE table_schema = current_schema()
           AND table_name = %s
        """,
        (table,),
    )
    return bool(cr.fetchone())


def _column_udt(cr, table, column):
    cr.execute(
        """
        SELECT udt_name
          FROM information_schema.columns
         WHERE table_schema = current_schema()
           AND table_name = %s
           AND column_name = %s
        """,
        (table, column),
    )
    row = cr.fetchone()
    return row[0] if row else None


def _ensure_grouping_table(cr):
    """Create budgetextension_grouping before ORM init so restored v17 data can be copied."""
    if _table_exists(cr, 'budgetextension_grouping'):
        return
    cr.execute(
        """
        CREATE TABLE budgetextension_grouping (
            id SERIAL PRIMARY KEY,
            name VARCHAR NOT NULL,
            create_uid INTEGER,
            create_date TIMESTAMP,
            write_uid INTEGER,
            write_date TIMESTAMP
        )
        """
    )
    _logger.info("Created budgetextension_grouping so Studio x_grouping rows can be migrated")


def _ensure_group_id_column(cr):
    if not _table_exists(cr, 'budgetextension_budget'):
        return
    if _column_udt(cr, 'budgetextension_budget', 'group_id'):
        return
    cr.execute("ALTER TABLE budgetextension_budget ADD COLUMN group_id INTEGER")


def _reset_grouping_id_sequence(cr):
    cr.execute("SELECT pg_get_serial_sequence('budgetextension_grouping', 'id')")
    row = cr.fetchone()
    sequence = row[0] if row else None
    if not sequence:
        return
    cr.execute("SELECT MAX(id) FROM budgetextension_grouping")
    max_id = cr.fetchone()[0]
    if max_id:
        cr.execute("SELECT setval(%s, %s, true)", (sequence, max_id))


def _studio_group_name_expr(cr):
    if _column_udt(cr, 'x_grouping', 'x_name'):
        return "COALESCE(NULLIF(BTRIM(x_name::text), ''), 'Group ' || id::text)"
    if _column_udt(cr, 'x_grouping', 'name'):
        return "COALESCE(NULLIF(BTRIM(name::text), ''), 'Group ' || id::text)"
    return "'Group ' || id::text"


def _copy_x_grouping_rows(cr):
    """Copy Studio x_grouping records into budgetextension.grouping.

    Returns {old_x_grouping_id: budgetextension_grouping.id}.
    """
    if not _table_exists(cr, 'x_grouping'):
        return {}
    _ensure_grouping_table(cr)
    cr.execute("SELECT id, %s FROM x_grouping" % _studio_group_name_expr(cr))
    studio_rows = cr.fetchall()
    cr.execute("SELECT id, name FROM budgetextension_grouping")
    existing = {row[0]: row[1] for row in cr.fetchall()}
    by_name = {}
    for gid, gname in existing.items():
        by_name.setdefault(gname, gid)

    id_map = {}
    copied = 0
    for old_id, name in studio_rows:
        name = name or ('Group %s' % old_id)
        if old_id in existing and existing[old_id] == name:
            id_map[old_id] = old_id
            continue
        if name in by_name:
            id_map[old_id] = by_name[name]
            continue
        if old_id not in existing:
            cr.execute(
                """
                INSERT INTO budgetextension_grouping
                    (id, name, create_uid, create_date, write_uid, write_date)
                VALUES (%s, %s, 1, NOW(), 1, NOW())
                """,
                (old_id, name),
            )
            id_map[old_id] = old_id
            existing[old_id] = name
            by_name[name] = old_id
            copied += 1
            continue
        cr.execute(
            """
            INSERT INTO budgetextension_grouping
                (name, create_uid, create_date, write_uid, write_date)
            VALUES (%s, 1, NOW(), 1, NOW())
            RETURNING id
            """,
            (name,),
        )
        new_id = cr.fetchone()[0]
        id_map[old_id] = new_id
        existing[new_id] = name
        by_name[name] = new_id
        copied += 1

    _reset_grouping_id_sequence(cr)
    if copied:
        _logger.info("Copied %s x_grouping row(s) into budgetextension_grouping", copied)
    return id_map


def _copy_varchar_studio_groups(cr):
    """When x_studio_group stored names (not ids), create grouping rows by name."""
    udt = _column_udt(cr, 'budgetextension_budget', 'x_studio_group')
    if udt not in ('varchar', 'text', 'bpchar'):
        return 0
    _ensure_grouping_table(cr)
    cr.execute(
        """
        INSERT INTO budgetextension_grouping (name, create_uid, create_date, write_uid, write_date)
        SELECT DISTINCT BTRIM(b.x_studio_group), 1, NOW(), 1, NOW()
          FROM budgetextension_budget b
         WHERE b.x_studio_group IS NOT NULL
           AND BTRIM(b.x_studio_group) <> ''
           AND NOT EXISTS (
                   SELECT 1
                     FROM budgetextension_grouping g
                    WHERE g.name = BTRIM(b.x_studio_group)
               )
        """
    )
    created = cr.rowcount
    _reset_grouping_id_sequence(cr)
    if created:
        _logger.info(
            "Created %s budgetextension_grouping row(s) from x_studio_group names",
            created,
        )
    return created


def _map_studio_group_to_group_id(cr, id_map):
    """Fill group_id from x_studio_group (integer ids or varchar names)."""
    if not _table_exists(cr, 'budgetextension_budget'):
        return
    _ensure_group_id_column(cr)
    udt = _column_udt(cr, 'budgetextension_budget', 'x_studio_group')
    if not udt:
        return

    mapped = 0
    if udt in ('int2', 'int4', 'int8'):
        for old_id, new_id in id_map.items():
            cr.execute(
                """
                UPDATE budgetextension_budget
                   SET group_id = %s
                 WHERE group_id IS NULL
                   AND x_studio_group = %s
                """,
                (new_id, old_id),
            )
            mapped += cr.rowcount
        cr.execute(
            """
            UPDATE budgetextension_budget b
               SET group_id = b.x_studio_group
             WHERE b.group_id IS NULL
               AND b.x_studio_group IS NOT NULL
               AND EXISTS (
                       SELECT 1
                         FROM budgetextension_grouping g
                        WHERE g.id = b.x_studio_group
                   )
            """
        )
        mapped += cr.rowcount
        if mapped:
            _logger.info("Mapped %s budget row(s) x_studio_group -> group_id", mapped)
        return

    if udt in ('varchar', 'text', 'bpchar'):
        cr.execute(
            """
            UPDATE budgetextension_budget
               SET x_studio_group = NULLIF(BTRIM(x_studio_group), '')
             WHERE x_studio_group IS NOT NULL
            """
        )
        cr.execute(
            """
            UPDATE budgetextension_budget b
               SET group_id = g.id
              FROM budgetextension_grouping g
             WHERE b.group_id IS NULL
               AND b.x_studio_group IS NOT NULL
               AND g.name = BTRIM(b.x_studio_group)
            """
        )
        mapped = cr.rowcount
        cr.execute(
            """
            UPDATE budgetextension_budget b
               SET group_id = g.id
              FROM budgetextension_grouping g
             WHERE b.group_id IS NULL
               AND b.x_studio_group ~ '^[0-9]+$'
               AND g.id = b.x_studio_group::integer
            """
        )
        mapped += cr.rowcount
        for old_id, new_id in id_map.items():
            cr.execute(
                """
                UPDATE budgetextension_budget
                   SET group_id = %s
                 WHERE group_id IS NULL
                   AND x_studio_group ~ '^[0-9]+$'
                   AND x_studio_group::integer = %s
                """,
                (new_id, old_id),
            )
            mapped += cr.rowcount
        if mapped:
            _logger.info("Mapped %s budget row(s) x_studio_group names -> group_id", mapped)


def _drop_studio_group_columns(cr):
    if not _table_exists(cr, 'budgetextension_budget'):
        return
    for column in _STUDIO_GROUP_FIELDS:
        if not _column_udt(cr, 'budgetextension_budget', column):
            continue
        cr.execute(
            'ALTER TABLE budgetextension_budget DROP COLUMN IF EXISTS "%s" CASCADE'
            % column
        )
        _logger.info("Dropped budgetextension_budget.%s after migrating to group_id", column)


def _cleanup_x_grouping_metadata(cr):
    """Remove Studio model x_grouping and leftover field metadata."""
    cr.execute(
        """
        DELETE FROM ir_model_fields
         WHERE relation = 'x_grouping'
            OR model = 'x_grouping'
            OR (model = 'budgetextension.budget'
                AND name IN ('x_studio_group', 'x_studio_field_L2tVT'))
        """
    )
    if _table_exists(cr, 'ir_model_access'):
        cr.execute(
            """
            DELETE FROM ir_model_access
             WHERE model_id IN (SELECT id FROM ir_model WHERE model = 'x_grouping')
            """
        )
    if _table_exists(cr, 'ir_rule'):
        cr.execute(
            """
            DELETE FROM ir_rule
             WHERE model_id IN (SELECT id FROM ir_model WHERE model = 'x_grouping')
            """
        )
    if _table_exists(cr, 'ir_model_constraint'):
        cr.execute(
            """
            DELETE FROM ir_model_constraint
             WHERE model IN (SELECT id FROM ir_model WHERE model = 'x_grouping')
            """
        )
    if _table_exists(cr, 'ir_model_relation'):
        cr.execute(
            """
            DELETE FROM ir_model_relation
             WHERE model IN (SELECT id FROM ir_model WHERE model = 'x_grouping')
            """
        )
    cr.execute("DELETE FROM ir_model WHERE model = 'x_grouping'")
    cr.execute(
        """
        DELETE FROM ir_model_data
         WHERE model = 'x_grouping'
            OR (
                model IN ('ir.model', 'ir.model.fields', 'ir.model.access', 'ir.rule')
                AND (
                    name ILIKE '%x_grouping%'
                    OR name ILIKE '%x_studio_group%'
                    OR name ILIKE '%x_studio_field_l2tvt%'
                )
            )
        """
    )
    if _table_exists(cr, 'ir_ui_view'):
        cr.execute(
            """
            UPDATE ir_ui_view
               SET arch_db = replace(arch_db::text, 'x_studio_group', 'group_id')::jsonb
             WHERE arch_db::text LIKE '%x_studio_group%'
               AND model IN (
                    'budgetextension.budget',
                    'extended.budget.opening.entry',
                    'extended.budget.opening.entry.details'
               )
            """
        )
    if _table_exists(cr, 'ir_act_window'):
        cr.execute(
            """
            UPDATE ir_act_window
               SET context = replace(context, 'x_studio_group', 'group_id')
             WHERE context LIKE '%x_studio_group%'
            """
        )
    if _table_exists(cr, 'ir_filters'):
        cr.execute(
            """
            UPDATE ir_filters
               SET context = replace(context, 'x_studio_group', 'group_id')
             WHERE context LIKE '%x_studio_group%'
            """
        )
        cr.execute(
            """
            UPDATE ir_filters
               SET domain = replace(domain, 'x_studio_group', 'group_id')
             WHERE domain LIKE '%x_studio_group%'
            """
        )
    if _table_exists(cr, 'x_grouping'):
        cr.execute("DROP TABLE IF EXISTS x_grouping CASCADE")
        _logger.info("Dropped leftover Studio table x_grouping")


def migrate_budget_grouping_data(cr):
    """Copy x_grouping / x_studio_group into budgetextension.grouping, then drop Studio leftovers."""
    _ensure_grouping_table(cr)
    _ensure_group_id_column(cr)
    id_map = _copy_x_grouping_rows(cr)
    _copy_varchar_studio_groups(cr)
    _map_studio_group_to_group_id(cr, id_map)
    _drop_studio_group_columns(cr)
    _cleanup_x_grouping_metadata(cr)


def align_x_studio_group_column(cr):
    """Kept for older 19.0.1.0.2 pre-migrate; now runs the full grouping migration."""
    migrate_budget_grouping_data(cr)


def pre_init_hook(env):
    migrate_budget_grouping_data(env.cr)


def post_init_hook(env):
    # Grouping table exists after first install; copy any remaining Studio rows.
    migrate_budget_grouping_data(env.cr)
