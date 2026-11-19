def migrate(cr, version):
    """Drop the paid module's company form extension for short_name.

    That view is no longer shipped by bi_mass_payslip_by_email, but it is
    still stored and gets merged into the company form before the field
    module is loaded. The field itself stays; mt_isy adds it on the form.
    """
    cr.execute(
        """
        DELETE FROM ir_ui_view
         WHERE id IN (
            SELECT res_id
              FROM ir_model_data
             WHERE module = 'bi_mass_payslip_by_email'
               AND name = 'company_view'
               AND model = 'ir.ui.view'
         )
        """
    )
    cr.execute(
        """
        DELETE FROM ir_model_data
         WHERE module = 'bi_mass_payslip_by_email'
           AND name = 'company_view'
           AND model = 'ir.ui.view'
        """
    )
    cr.execute(
        """
        UPDATE ir_model_data
           SET module = 'save_edit_auto_restrict'
         WHERE module = 'bi_mass_payslip_by_email'
           AND name = 'field_res_company__short_name'
           AND model = 'ir.model.fields'
        """
    )
