# -*- coding: utf-8 -*-
"""Reassign mt_isy xmlids so existing payroll records are updated, not duplicated."""

import logging

_logger = logging.getLogger(__name__)

XMLIDS_FROM_MT_ISY = (
    'access_hr_employee_bank_report_manager',
    'access_hr_payslip_approval',
    'access_hr_payslip_approval_details',
    'access_hr_payslip_approval_generation',
    'access_hr_payslip_bank_details_payroll_user',
    'access_hr_payslip_bank_details_portal',
    'access_hr_payslip_bank_details_user',
    'access_hr_payslip_cash_allocation_requests_payroll_user',
    'access_hr_payslip_cash_allocation_requests_portal',
    'access_hr_payslip_cash_allocation_requests_user',
    'access_hr_payslip_deduction_details_payroll_user',
    'access_hr_payslip_deduction_details_portal',
    'access_hr_payslip_deduction_details_user',
    'access_hr_payslip_process_request_payroll_user',
    'access_hr_payslip_process_request_portal',
    'access_hr_payslip_process_request_user',
    'access_payroll_request_report',
    'access_payroll_request_report_employees',
    'action_payroll_adjustment_details',
    'action_report_payslip_cashpack',
    'action_server_payslip_cashpack',
    'action_server_payslip_custom',
    'action_view_hr_employee_bank_report_tree',
    'action_view_hr_payslip_approval_generation_wizard',
    'action_view_hr_payslip_approval_tree',
    'action_view_hr_payslip_process_request_tree',
    'action_view_payroll_request_report',
    'action_website_payslip_process_request_portal',
    'all_payslip_process_request',
    'group_isy_annual_salary_modify',
    'group_isy_annual_salary_modify_reminder',
    'group_isy_annual_salary_modify_reminder_mail_template',
    'group_isy_hrpayslip_approval_checker',
    'group_isy_payslip_process_modify_requestor',
    'group_isy_payslip_process_requestor',
    'group_isy_payslip_process_requestor_rule',
    'group_isy_payslip_process_requestor_rule_portal',
    'hr_contract_view_form_inherit_studio',
    'hr_payroll_structure_type_view_form_inherit',
    'hr_payroll_structure_view_form_inherit',
    'hr_payslip_process_request_report_pdf',
    'hr_payslip_process_request_report_pdf_view',
    'ir_cron_payroll_process_request_update',
    'menu_action_view_hr_employee_bank_report_tree',
    'menu_action_view_hr_payslip_approval_generation_wizard',
    'menu_action_view_hr_payslip_approval_tree',
    'menu_hr_payroll_process_root',
    'menu_hr_payroll_process_sub_reporting_root',
    'menu_hr_payroll_process_sub_root',
    'menu_hr_payslip_process_request',
    'menu_hr_pre_payslip',
    'menu_payroll_adjustment_details',
    'menu_payslip_process_request_portal',
    'menu_view_payroll_request_report',
    'model_hr_employee_bank_report',
    'model_hr_payslip_approval',
    'model_hr_payslip_approval_details',
    'model_hr_payslip_approval_generation',
    'model_hr_payslip_bank_details',
    'model_hr_payslip_cash_allocation_requests',
    'model_hr_payslip_deduction_details',
    'model_hr_payslip_process_request',
    'model_hr_payslip_settlement',
    'model_payroll_request_report',
    'model_payroll_request_report_employees',
    'mt_isy_hr_contract_view_form_inherit',
    'mt_isy_hr_contract_view_form_inherit_non_readonly',
    'paperformat_hr_payslip_process_request_report_pdf',
    'paperformat_payslip_cashpack',
    'paperformat_payslip_with_adjustment',
    'payslip_process_request',
    'portal_my_payslip_process_requests',
    'portal_payslip_process_request',
    'report_payslip_adjustment_details',
    'report_payslip_adjustment_details_view',
    'report_payslip_cashpack',
    'res_user_form_view_mt_isy',
    'seq_hr_payslip_approval',
    'seq_hr_payslip_process_request',
    'view_hr_employee_bank_report_form',
    'view_hr_employee_bank_report_tree',
    'view_hr_employee_bank_report_tree_search',
    'view_hr_payslip_approval_form',
    'view_hr_payslip_approval_generation_wizard',
    'view_hr_payslip_approval_search',
    'view_hr_payslip_approval_tree',
    'view_hr_payslip_process_request_form',
    'view_hr_payslip_process_request_form_readonly_inherit',
    'view_hr_payslip_process_request_search',
    'view_hr_payslip_process_request_tree',
    'view_payroll_adjustment_details_tree',
    'view_payroll_request_report',
    'action_print_payslip_server',
    'action_report_hr_payslip',
    'report_payslip_template',
)

SOURCE_MODULES = (
    'mt_isy',
    'isy_employee',
    'hr_payslip_pdf_report',
)


def reassign_xmlids(env):
    """Point existing payroll xmlids at isy_hr_payroll before data files load."""
    env.cr.execute(
        """
        UPDATE ir_model_data
           SET module = 'isy_hr_payroll'
         WHERE module = ANY(%s)
           AND name = ANY(%s)
        """,
        [list(SOURCE_MODULES), list(XMLIDS_FROM_MT_ISY)],
    )
    _logger.info(
        "isy_hr_payroll: reassigned %s xmlids from mt_isy/isy_employee/hr_payslip_pdf_report",
        env.cr.rowcount,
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


def drop_varchar_version_department(cr):
    """Studio stored department names (e.g. HSSE); v19 field is Many2one."""
    if not _table_exists(cr, 'hr_version'):
        return
    udt = _column_udt(cr, 'hr_version', 'x_studio_department')
    if not udt or udt in ('int4', 'int8'):
        return
    cr.execute(
        """
        SELECT con.conname
          FROM pg_constraint con
          JOIN pg_class rel ON rel.oid = con.conrelid
          JOIN pg_attribute att ON att.attrelid = rel.oid AND att.attnum = ANY (con.conkey)
         WHERE rel.relname = 'hr_version'
           AND con.contype = 'f'
           AND att.attname = 'x_studio_department'
        """
    )
    for (conname,) in cr.fetchall():
        cr.execute(
            "ALTER TABLE hr_version DROP CONSTRAINT IF EXISTS %s"
            % _quote_ident(conname)
        )
    cr.execute('ALTER TABLE hr_version DROP COLUMN "x_studio_department"')
    _logger.info(
        "Dropped varchar hr_version.x_studio_department; "
        "it will be recreated as Many2one from employee department"
    )


def pre_init_hook(env):
    reassign_xmlids(env)
    drop_varchar_version_department(env.cr)
