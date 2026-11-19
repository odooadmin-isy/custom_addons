# -*- coding: utf-8 -*-
"""Reassign xmlids from mt_isy and the retired employee modules; drop those modules."""

import logging

_logger = logging.getLogger(__name__)

XMLIDS_TO_MOVE = (
    'employee_studio_inherit_form_view',
    # income statement
    'access_employee_income_statement_user',
    'access_employee_income_statement_wizard_user',
    'menu_isy_employee_income_statement_root',
    'view_isy_employee_income_statement_tree',
    'view_employee_income_statement_search',
    'view_isy_employee_income_statement_form',
    'action_isy_employee_income_statement',
    'menu_isy_employee_income_statement',
    'view_isy_employee_income_statement_wizard',
    'action_isy_employee_income_statement_wizard',
    'menu_isy_employee_income_statement_wizard',
    'paperformat_employee_income_statement',
    'report_employee_income_statement',
    'employee_income_statement_layout',
    'report_employee_income_statement_view',
    'model_employee_income_statement',
    'model_employee_income_statement_wizard',
    # new year income tax
    'access_employee_new_year_income_tax_user',
    'seq_employee_new_year_income_tax',
    'menu_isy_employee_new_year_income_tax_root',
    'view_isy_employee_new_year_income_tax_tree',
    'view_employee_new_year_income_tax_search',
    'view_isy_employee_new_year_income_tax_form',
    'action_isy_employee_new_year_income_tax',
    'menu_isy_employee_new_year_income_tax',
    'model_employee_new_year_income_tax',
)

SOURCE_MODULES = (
    'mt_isy',
    'isy_employee_income_statement',
    'isy_employee_new_year_income_tax',
)

RETIRED_MODULES = (
    'isy_employee_income_statement',
    'isy_employee_new_year_income_tax',
)


def reassign_xmlids(cr):
    cr.execute(
        """
        UPDATE ir_model_data
           SET module = 'isy_employee'
         WHERE module = ANY(%s)
           AND name = ANY(%s)
        """,
        [list(SOURCE_MODULES), list(XMLIDS_TO_MOVE)],
    )
    _logger.info("isy_employee: reassigned %s xmlids", cr.rowcount)


SALARY_XMLIDS_BACK_TO_MT_ISY = (
    'group_isy_annual_salary_modify',
    'group_isy_annual_salary_modify_reminder',
    'group_isy_annual_salary_modify_reminder_mail_template',
    'hr_contract_view_form_inherit_studio',
    'mt_isy_hr_contract_view_form_inherit_non_readonly',
)


def restore_salary_xmlids(cr):
    # Keep leftover salary xmlids out of isy_employee. isy_hr_payroll's
    # pre_init_hook then claims them from mt_isy.
    cr.execute(
        """
        UPDATE ir_model_data
           SET module = 'mt_isy'
         WHERE module = 'isy_employee'
           AND name = ANY(%s)
        """,
        [list(SALARY_XMLIDS_BACK_TO_MT_ISY)],
    )
    _logger.info("isy_employee: restored %s salary xmlids to mt_isy", cr.rowcount)


def retire_old_employee_modules(cr):
    cr.execute(
        """
        UPDATE ir_module_module
           SET state = 'uninstalled'
         WHERE name = ANY(%s)
           AND state IN ('installed', 'to upgrade', 'to remove', 'to install')
        """,
        [list(RETIRED_MODULES)],
    )
    cr.execute(
        """
        DELETE FROM ir_module_module_dependency
         WHERE name = ANY(%s)
            OR module_id IN (
                SELECT id FROM ir_module_module WHERE name = ANY(%s)
            )
        """,
        [list(RETIRED_MODULES), list(RETIRED_MODULES)],
    )
    _logger.info("isy_employee: retired old employee modules")


def pre_init_hook(env):
    restore_salary_xmlids(env.cr)
    reassign_xmlids(env.cr)
    retire_old_employee_modules(env.cr)


def post_init_hook(env):
    retire_old_employee_modules(env.cr)
