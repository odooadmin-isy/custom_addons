# -*- coding: utf-8 -*-
import json

from lxml import etree


def migrate(cr, version):
    """Drop the Studio text field x_department on payslip approval lines.

    department_id on the same model replaces it and follows the employee department.
    """
    if not version:
        return
    _remove_department_from_views(cr)
    _drop_manual_field(cr, 'hr.payslip.approval.details', 'x_department')


def _remove_department_from_views(cr):
    cr.execute("""
        SELECT id, arch_db
          FROM ir_ui_view
         WHERE model = 'hr.payslip.approval'
           AND arch_db::text LIKE '%%x_department%%'
    """)
    for view_id, arch_db in cr.fetchall():
        if isinstance(arch_db, str):
            arch_db = json.loads(arch_db)
        changed = False
        for lang, arch in list(arch_db.items()):
            if not arch or 'x_department' not in arch:
                continue
            root = etree.fromstring(arch.encode())
            for node in root.xpath("//xpath[field[@name='x_department']]"):
                fields = node.xpath("./field")
                if len(fields) == 1 and fields[0].get('name') == 'x_department':
                    node.getparent().remove(node)
                    changed = True
            for node in root.xpath("//field[@name='x_department']"):
                node.getparent().remove(node)
                changed = True
            if changed:
                arch_db[lang] = etree.tostring(root, encoding='unicode')
        if changed:
            cr.execute(
                "UPDATE ir_ui_view SET arch_db = %s::jsonb WHERE id = %s",
                (json.dumps(arch_db), view_id),
            )


def _drop_manual_field(cr, model, name):
    cr.execute(
        "SELECT id FROM ir_model_fields WHERE model = %s AND name = %s",
        (model, name),
    )
    row = cr.fetchone()
    if row:
        field_id = row[0]
        cr.execute("""
            SELECT tc.table_name, kcu.column_name
              FROM information_schema.table_constraints tc
              JOIN information_schema.key_column_usage kcu
                ON tc.constraint_name = kcu.constraint_name
               AND tc.table_schema = kcu.table_schema
              JOIN information_schema.constraint_column_usage ccu
                ON ccu.constraint_name = tc.constraint_name
               AND ccu.table_schema = tc.table_schema
             WHERE tc.constraint_type = 'FOREIGN KEY'
               AND tc.table_schema = 'public'
               AND ccu.table_name = 'ir_model_fields'
               AND ccu.column_name = 'id'
        """)
        for table, column in cr.fetchall():
            if table == 'ir_model_fields':
                cr.execute(
                    'UPDATE ir_model_fields SET "%s" = NULL WHERE "%s" = %%s' % (column, column),
                    (field_id,),
                )
            else:
                cr.execute(
                    'DELETE FROM "%s" WHERE "%s" = %%s' % (table, column),
                    (field_id,),
                )
        cr.execute("DELETE FROM ir_model_fields WHERE id = %s", (field_id,))
    cr.execute(
        "ALTER TABLE hr_payslip_approval_details DROP COLUMN IF EXISTS x_department"
    )
