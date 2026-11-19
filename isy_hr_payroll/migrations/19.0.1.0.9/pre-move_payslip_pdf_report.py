def migrate(cr, version):
    cr.execute(
        """
        UPDATE ir_model_data d
           SET module = 'isy_hr_payroll'
         WHERE d.module = 'hr_payslip_pdf_report'
           AND d.name IN (
                'action_print_payslip_server',
                'action_report_hr_payslip',
                'report_payslip_template'
           )
           AND NOT EXISTS (
                SELECT 1
                  FROM ir_model_data existing
                 WHERE existing.module = 'isy_hr_payroll'
                   AND existing.name = d.name
           )
        """
    )
    cr.execute(
        """
        UPDATE ir_module_module
           SET state = 'uninstalled'
         WHERE name = 'hr_payslip_pdf_report'
           AND state IN ('installed', 'to upgrade', 'to remove', 'to install')
        """
    )
