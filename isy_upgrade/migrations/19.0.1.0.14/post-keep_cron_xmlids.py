# -*- coding: utf-8 -*-


def migrate(cr, version):
    cr.execute("""
        UPDATE ir_model_data d
           SET noupdate = true
         WHERE d.model = 'ir.actions.server'
           AND d.name LIKE '%\\_ir_actions_server' ESCAPE '\\'
           AND EXISTS (
                SELECT 1 FROM ir_cron c
                 WHERE c.ir_actions_server_id = d.res_id
           )
    """)
    cr.execute("""
        UPDATE ir_model_data
           SET module = 'isy_hr_payroll',
               noupdate = true
         WHERE module = 'mt_isy'
           AND name = 'ir_cron_payroll_process_request_update_ir_actions_server'
           AND NOT EXISTS (
                SELECT 1 FROM ir_model_data
                 WHERE module = 'isy_hr_payroll'
                   AND name = 'ir_cron_payroll_process_request_update_ir_actions_server'
           )
    """)
    cr.execute("""
        UPDATE mail_template
           SET body_type = 'qweb'
         WHERE body_type = 'jinja2'
    """)
