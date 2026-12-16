-- Leftover v17 data only. Safe to re-run. Does not change third-party addon files.
-- Odoo 19 resource dropped res.company.tz. The old company form extension
-- is still in the database, so mail fails view validation with
-- Field "tz" does not exist in model "res.company".
DELETE FROM ir_ui_view
 WHERE id IN (
        SELECT res_id
          FROM ir_model_data
         WHERE module = 'resource'
           AND model = 'ir.ui.view'
           AND name = 'view_company_form_inherit_resource'
       );

DELETE FROM ir_model_data
 WHERE module = 'resource'
   AND model = 'ir.ui.view'
   AND name = 'view_company_form_inherit_resource';

DELETE FROM ir_model_data
 WHERE model = 'ir.model.fields'
   AND res_id IN (
        SELECT id
          FROM ir_model_fields
         WHERE model = 'res.company'
           AND name = 'tz'
       );

DELETE FROM ir_model_fields
 WHERE model = 'res.company'
   AND name = 'tz';

--   PGPASSWORD=odoo psql -h 127.0.0.1 -U odoo -d v19 -f pre_upgrade.sql

DELETE FROM ir_ui_view
 WHERE id IN (
        SELECT res_id
          FROM ir_model_data
         WHERE module = 'access_restriction_by_ip'
           AND model = 'ir.ui.view'
           AND name = 'res_users_allowed_ips'
       );

DELETE FROM ir_model_data
 WHERE module = 'access_restriction_by_ip'
   AND model = 'ir.ui.view'
   AND name = 'res_users_allowed_ips';

UPDATE ir_ui_view
   SET arch_db = (
        SELECT jsonb_object_agg(
            key,
            to_jsonb(replace(replace(value #>> '{}', 'name="allowed_ips"', 'name="allowed_ip_ids"'), $$name='allowed_ips'$$, $$name='allowed_ip_ids'$$))
        )
          FROM jsonb_each(arch_db)
   )
 WHERE arch_db IS NOT NULL
   AND arch_db::text LIKE '%allowed_ips%'
   AND arch_db::text NOT LIKE '%allowed_ip_ids%';

DELETE FROM ir_model_data
 WHERE module = 'access_restriction_by_ip'
   AND model = 'ir.model.fields'
   AND name IN ('field_res_users__allowed_ips', 'field_allowed_ips__users_ip');

DELETE FROM ir_model_fields
 WHERE (model = 'res.users' AND name = 'allowed_ips')
    OR (model = 'allowed.ips' AND name = 'users_ip');

-- create_customer_invoice: xmlid was ir.actions.act_window, v19 wants ir.actions.server
DELETE FROM ir_act_window
 WHERE id IN (
        SELECT res_id
          FROM ir_model_data
         WHERE module = 'create_customer_invoice'
           AND name = 'action_create_invoice'
           AND model = 'ir.actions.act_window'
       );

DELETE FROM ir_actions
 WHERE id IN (
        SELECT res_id
          FROM ir_model_data
         WHERE module = 'create_customer_invoice'
           AND name = 'action_create_invoice'
           AND model = 'ir.actions.act_window'
       );

DELETE FROM ir_model_data
 WHERE module = 'create_customer_invoice'
   AND name = 'action_create_invoice'
   AND model = 'ir.actions.act_window';

-- Paid sequence modules are replaced by isy_journal_sequence / isy_leave_sequence.
-- Uninstall them in SQL so this -u all never loads their v17 field domains.
DELETE FROM ir_ui_view
 WHERE id IN (
        SELECT res_id
          FROM ir_model_data
         WHERE module IN ('journal_sequence', 'leave_sequence')
           AND model = 'ir.ui.view'
       );

DELETE FROM ir_model_data
 WHERE module IN ('journal_sequence', 'leave_sequence')
   AND model = 'ir.ui.view';

UPDATE ir_module_module
   SET state = 'uninstalled'
 WHERE name IN ('journal_sequence', 'leave_sequence')
   AND state IN ('installed', 'to upgrade', 'to remove');

-- Payslip PDF report now lives in isy_hr_payroll. Keep the existing
-- report, template, and print action by moving their xmlids first.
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
   );

UPDATE ir_module_module
   SET state = 'uninstalled'
 WHERE name = 'hr_payslip_pdf_report'
   AND state IN ('installed', 'to upgrade', 'to remove', 'to install');

-- web_chatter_position_cr and web_notify live in external_addons for v19.
-- Do not uninstall them.

-- Missing v17 addons still inject CSS/JS via leftover ir.asset rows.
-- That makes web.assets_web fail to compile ("A css error occured...").
DELETE FROM ir_ui_view
 WHERE id IN (
        SELECT res_id
          FROM ir_model_data
         WHERE module IN ('pos_multi_currency', 'bi_pos_order_note')
           AND model = 'ir.ui.view'
       );

DELETE FROM ir_model_data
 WHERE module IN ('pos_multi_currency', 'bi_pos_order_note')
   AND model IN ('ir.ui.view', 'ir.asset');

DELETE FROM ir_asset
 WHERE path LIKE '/pos_multi_currency/%'
    OR path LIKE '/bi_pos_order_note/%'
    OR path LIKE 'bi_pos_order_note/%'
    OR path IN (
        '/rowno_in_tree/static/src/js/list_view.js',
        '/user_recent_log/static/src/js/custom_rpc.js',
        '/user_recent_log/static/src/js/user_menu_custom.js',
        '/password_security/static/src/js/signup_policy.js',
        '/password_security/static/src/js/password_gauge.js',
        '/web_notify/static/src/scss/webclient.scss',
        '/web_notify/static/src/js/web_client.js',
        '/web_notify/static/src/js/widgets/notification.js'
    );

DELETE FROM ir_attachment
 WHERE res_model = 'ir.ui.view'
   AND (
        name ILIKE 'web.assets_web%'
     OR name ILIKE 'web.assets_frontend%'
     OR name ILIKE 'web.assets_backend%'
     OR name ILIKE 'point_of_sale.assets%'
     OR name ILIKE '%.assets_%'
   );

UPDATE ir_module_module
   SET state = 'uninstalled'
 WHERE name IN ('pos_multi_currency', 'bi_pos_order_note', 'crnd_web_float_full_time_widget')
   AND state IN ('installed', 'to upgrade', 'to remove');

-- Studio stored hr.employee ids on hr_leave.x_studio_approver_2 (not res.users).
UPDATE hr_leave
   SET x_studio_approver_2 = NULL
 WHERE x_studio_approver_2 IS NOT NULL
   AND NOT EXISTS (
        SELECT 1 FROM hr_employee e
         WHERE e.id = hr_leave.x_studio_approver_2
   );

UPDATE ir_model_fields
   SET ttype = 'many2one',
       relation = 'hr.employee',
       relation_field = NULL
 WHERE model = 'hr.leave'
   AND name = 'x_studio_approver_2';

-- rowno_in_tree patches ListRenderer.onMounted with this.render(), which freezes
-- the OWL webclient so navbar/app menus cannot be clicked.
DELETE FROM ir_ui_view
 WHERE id IN (
        SELECT res_id
          FROM ir_model_data
         WHERE module IN ('rowno_in_tree', 'odoo_web_login')
           AND model = 'ir.ui.view'
       );

DELETE FROM ir_model_data
 WHERE module IN ('rowno_in_tree', 'odoo_web_login')
   AND model IN ('ir.ui.view', 'ir.asset');

UPDATE ir_module_module
   SET state = 'uninstalled'
 WHERE name IN ('rowno_in_tree', 'odoo_web_login')
   AND state IN ('installed', 'to upgrade', 'to remove');

-- DELETE FROM ir_attachment
--  WHERE res_model = 'ir.ui.view'
--    AND (
--         name ILIKE 'web.assets_web%'
--      OR name ILIKE 'web.assets_frontend%'
--      OR name ILIKE 'web.assets_backend%'
--      OR name ILIKE 'point_of_sale.assets%'
--      OR name ILIKE '%.assets_%'
--    );


DELETE FROM ir_asset
 WHERE path LIKE '/rowno_in_tree/%'
    OR path LIKE '/odoo_web_login/%'
    OR path IN (
        '/web_widget_timepicker/static/src/js/web_widget_timepicker.js'
    );

-- mt_isy is installed/to upgrade after restore, but the modules split out of
-- it are not. Odoo 19 "-u all" only upgrades base, and button_upgrade does
-- not install dependencies of a module that is already "to upgrade", so
-- mt_isy is skipped. Name the split modules here; the dependency table may
-- still be the v17 list when this script runs.
UPDATE ir_module_module
   SET state = 'to install'
 WHERE name IN (
        'isy_sync_powerschool_data',
        'isy_employee',
        'isy_hr_leave',
        'isy_hr_payroll',
        'isy_purchase',
        'isy_stock'
   )
   AND state = 'uninstalled';

UPDATE ir_module_module dep
   SET state = 'to install'
  FROM ir_module_module mt
  JOIN ir_module_module_dependency d ON d.module_id = mt.id
 WHERE mt.name = 'mt_isy'
   AND mt.state IN ('installed', 'to upgrade', 'to install')
   AND dep.name = d.name
   AND dep.state = 'uninstalled';

-- Leftover v17 ir.asset rows. mt_isy.js is not in the v19 manifest. Fetching
-- it while mt_isy is not in the registry raises
-- "Unallowed to fetch files from addon mt_isy".
DELETE FROM ir_asset
 WHERE path LIKE '/mt_isy/%'
    OR path LIKE 'mt_isy/%';

-- Drop leftover ir.asset only for addons that are still not going to load.
DELETE FROM ir_asset
 WHERE split_part(ltrim(path, '/'), '/', 1) IN (
        SELECT m.name
          FROM ir_module_module m
         WHERE m.state NOT IN ('installed', 'to upgrade', 'to install')
            OR EXISTS (
                SELECT 1
                  FROM ir_module_module_dependency d
                  JOIN ir_module_module dep ON dep.name = d.name
                 WHERE d.module_id = m.id
                   AND dep.state NOT IN ('installed', 'to upgrade', 'to install')
            )
       );

UPDATE ir_module_module
   SET state = 'uninstalled'
 WHERE name IN ('odoo_web_login')
   AND state IN ('installed', 'to upgrade', 'to remove');

DELETE FROM ir_attachment
 WHERE res_model = 'ir.ui.view'
   AND (
        name ILIKE 'web.assets_web%'
     OR name ILIKE 'web.assets_frontend%'
     OR name ILIKE 'web.assets_backend%'
     OR name ILIKE 'point_of_sale.assets%'
     OR name ILIKE '%.assets_%'
   );

-- Expired enterprise trial puts an invisible full-screen overlay over /odoo.
-- Within 30 days of expiry the banner is also injected into the home-menu
-- .container; hiding that parent removed every app icon.
UPDATE ir_config_parameter
   SET value = '2027-12-31 23:59:59'
 WHERE key = 'database.expiration_date'
   AND value < '2027-12-31';

-- pos_restrict product ir.rules run on every backend product read for POS
-- users, including Administrator. That blocks archived products on the user form.
UPDATE ir_rule
   SET active = false
 WHERE id IN (
        SELECT res_id
          FROM ir_model_data
         WHERE module = 'pos_restrict'
           AND name IN (
                'product_template_restrict',
                'product_template_manager_restrict',
                'product_product_restrict',
                'product_product_manager_restrict'
           )
       );

-- Studio leftover root menus appear as extra /odoo home icons.
-- The same reports already exist under Payroll → Reporting.
UPDATE ir_ui_menu
   SET active = false
 WHERE active = true
   AND parent_id IS NULL
   AND (
        name->>'en_US' IN ('Payslip Details', 'Payroll Variance Report')
     OR name::text ILIKE '%Payslip Details%'
     OR name::text ILIKE '%Payroll Variance Report%'
   );

-- POS Settings reads these isy_pos_addon columns even before -u creates them.
ALTER TABLE pos_config ADD COLUMN IF NOT EXISTS show_product_price boolean DEFAULT true;
ALTER TABLE pos_config ADD COLUMN IF NOT EXISTS show_closing_cash_count boolean DEFAULT true;

-- Paid user_product_restriction _search applies to Administrator and drops
-- active_test, so archived products (e.g. template 1922) 403 the user form.
UPDATE ir_module_module
   SET state = 'to install'
 WHERE name = 'isy_user_product_restriction'
   AND state = 'uninstalled'
   AND EXISTS (
        SELECT 1
          FROM ir_module_module
         WHERE name = 'user_product_restriction'
           AND state IN ('installed', 'to upgrade', 'to install')
       );

-- Old mt_isy groups were recreated by capex_opex_report, but views still
-- use the mt_isy xmlids and ir.model.access still points at them. Leave the
-- groups in place or -u mt_isy dies on a foreign key.
UPDATE ir_model_data
   SET noupdate = true
 WHERE module = 'mt_isy'
   AND model = 'res.groups'
   AND COALESCE(noupdate, false) = false;

-- password_security treats a blank or old password_write_date as expired and
-- sends every login to the reset-password page after a restore.
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
          FROM information_schema.columns
         WHERE table_name = 'res_users'
           AND column_name = 'password_write_date'
    ) THEN
        UPDATE res_users
           SET password_write_date = NOW()
         WHERE active
           AND COALESCE(share, false) = false
           AND (
                password_write_date IS NULL
             OR password_write_date < NOW() - INTERVAL '60 days'
           );
    END IF;
END $$;

-- Interco Comparison (account_reports) groups by interco_company,
-- interco_account_type and interco_account. Those are not fields on
-- account.move.line in Odoo 19. -u all deletes the leftover report and the
-- group-by check aborts the unlink.
UPDATE account_report_line
   SET groupby = NULL,
       user_groupby = NULL
 WHERE COALESCE(groupby, '') ILIKE '%interco_%'
    OR COALESCE(user_groupby, '') ILIKE '%interco_%';


