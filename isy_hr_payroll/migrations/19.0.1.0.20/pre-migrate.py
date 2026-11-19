# -*- coding: utf-8 -*-


def migrate(cr, version):
    """Odoo 19 payslip states are draft/validated/paid/cancel.

    Older payslips stored the confirmed state as 'done' (and 'verify' while
    waiting). state_display copies state and rejects those values.
    """
    cr.execute("""
        SELECT column_name
          FROM information_schema.columns
         WHERE table_name = 'hr_payslip'
           AND column_name IN ('state', 'state_display')
    """)
    columns = {row[0] for row in cr.fetchall()}
    if 'state' in columns:
        cr.execute("""
            UPDATE hr_payslip
               SET state = 'validated'
             WHERE state = 'done'
        """)
        cr.execute("""
            UPDATE hr_payslip
               SET state = 'draft'
             WHERE state = 'verify'
        """)
    if 'state_display' in columns:
        cr.execute("""
            UPDATE hr_payslip
               SET state_display = 'validated'
             WHERE state_display = 'done'
        """)
        cr.execute("""
            UPDATE hr_payslip
               SET state_display = 'draft'
             WHERE state_display = 'verify'
        """)
