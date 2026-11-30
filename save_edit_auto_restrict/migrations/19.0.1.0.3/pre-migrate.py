# -*- coding: utf-8 -*-

# Split out of mt_isy. -u all leaves mt_isy at "to upgrade" and never
# installs these, so mt_isy is skipped and its views fail validation.
_MT_ISY_MODULES = (
    'isy_sync_powerschool_data',
    'isy_employee',
    'isy_hr_leave',
    'isy_hr_payroll',
    'isy_purchase',
    'isy_stock',
)


def migrate(cr, version):
    _queue_mt_isy_modules(cr)
    _fill_required_amounts(cr)
    _archive_duplicate_versions(cr)
    _strip_view_modifiers(cr)


def _queue_mt_isy_modules(cr):
    from odoo import SUPERUSER_ID, api

    env = api.Environment(cr, SUPERUSER_ID, {})
    Module = env['ir.module.module']
    Module.update_list()
    modules = Module.search([
        ('name', 'in', list(_MT_ISY_MODULES)),
        ('state', '=', 'uninstalled'),
    ])
    if modules:
        modules.button_install()


def _fill_required_amounts(cr):
    cr.execute(
        """
        UPDATE budgetextension_budget
           SET planned_amount_100 = 0
         WHERE planned_amount_100 IS NULL
        """
    )
    cr.execute(
        """
        UPDATE budgetextension_budget
           SET percentage = 0
         WHERE percentage IS NULL
        """
    )


def _archive_duplicate_versions(cr):
    """Keep one active version per employee, company, and date.

    The version that has a contract start date is the contract. A later
    employee version can share that date when the employee was hired on
    the contract start date, and that shell must not replace the contract.
    """
    cr.execute(
        """
        UPDATE hr_version
           SET active = FALSE
         WHERE id IN (
            SELECT id
              FROM (
                    SELECT id,
                           row_number() OVER (
                               PARTITION BY employee_id, company_id, date_version
                               ORDER BY (contract_date_start IS NOT NULL) DESC, id DESC
                           ) AS rn
                      FROM hr_version
                     WHERE active
                       AND employee_id IS NOT NULL
                   ) ranked
             WHERE rn > 1
         )
        """
    )


def _strip_view_modifiers(cr):
    """Odoo 19 rejects the v17 ``modifiers`` attribute on Studio views."""
    cr.execute(
        r"""
        UPDATE ir_ui_view
           SET arch_db = (
                SELECT jsonb_object_agg(
                    key,
                    regexp_replace(
                        value,
                        ' modifiers=("[^"]*"|''[^'']*'')',
                        '',
                        'g'
                    )
                )
                  FROM jsonb_each_text(arch_db)
           )
         WHERE arch_db::text LIKE '%modifiers=%'
        """
    )
