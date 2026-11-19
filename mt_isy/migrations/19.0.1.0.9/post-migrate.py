# -*- coding: utf-8 -*-


def migrate(cr, version):
    """Restored advance requests have no adv_exp_type, so the Advance and
    Reimbursement menus hide them. Number prefixes come from the v17 sequences.
    """
    cr.execute("""
        UPDATE employee_advance_expense
           SET adv_exp_type = 'expense'
         WHERE adv_exp_type IS NULL
           AND name LIKE 'ADV-RBT%'
    """)
    cr.execute("""
        UPDATE employee_advance_expense
           SET adv_exp_type = 'advance'
         WHERE adv_exp_type IS NULL
           AND (
                name LIKE 'ADV-EXP%'
                OR name = 'New'
                OR name IS NULL
                OR btrim(name) = ''
           )
    """)
