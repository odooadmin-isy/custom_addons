# -*- coding: utf-8 -*-


def migrate(cr, version):
    """Status on the list must follow the payslip state, not Warning/Error."""
    cr.execute("""
        SELECT 1
          FROM information_schema.columns
         WHERE table_name = 'hr_payslip'
           AND column_name = 'state_display'
    """)
    if not cr.fetchone():
        return
    cr.execute("""
        UPDATE hr_payslip
           SET state_display = state
         WHERE state_display IN ('warning', 'error')
           AND state IN ('draft', 'validated', 'paid', 'cancel')
    """)
