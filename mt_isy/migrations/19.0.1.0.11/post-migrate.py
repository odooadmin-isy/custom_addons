# -*- coding: utf-8 -*-

_GROUP_PRIVILEGE = (
    ('group_adv_reimb_first_checker', 'privilege_adv_reimb_first_checker'),
    ('group_adv_reimb_checker', 'privilege_adv_reimb_checker'),
    ('group_adv_reimb_approver', 'privilege_adv_reimb_approver'),
    ('group_adv_reimb_special_approver', 'privilege_adv_reimb_special_approver'),
)


def migrate(cr, version):
    """Link Adv/Reimb groups to their privileges.

    The groups were created with noupdate, so later XML that sets
    privilege_id was never applied. Without that link the category
    ISY - Adv/Reimb is omitted from the user form.
    """
    cr.execute(
        """
        UPDATE ir_model_data
           SET noupdate = FALSE
         WHERE module = 'mt_isy'
           AND model = 'res.groups'
           AND name = ANY(%s)
        """,
        [[name for name, _privilege in _GROUP_PRIVILEGE]],
    )
    for group_xmlid, privilege_xmlid in _GROUP_PRIVILEGE:
        cr.execute(
            """
            UPDATE res_groups g
               SET privilege_id = pd.res_id
              FROM ir_model_data gd, ir_model_data pd
             WHERE gd.module = 'mt_isy'
               AND gd.name = %s
               AND gd.model = 'res.groups'
               AND gd.res_id = g.id
               AND pd.module = 'mt_isy'
               AND pd.name = %s
               AND pd.model = 'res.groups.privilege'
            """,
            [group_xmlid, privilege_xmlid],
        )
