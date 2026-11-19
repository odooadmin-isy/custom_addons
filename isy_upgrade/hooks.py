# -*- coding: utf-8 -*-
"""Rewrite leftover v17 view XML so v19 third-party modules can load."""

import logging

_logger = logging.getLogger(__name__)

_OLD_IP_VIEW_XMLID = 'res_users_allowed_ips'
_IP_MODULE = 'access_restriction_by_ip'


def _replace_jsonb_xml(cr, table, column, old, new):
    cr.execute(
        """
        SELECT 1
          FROM information_schema.columns
         WHERE table_name = %s
           AND column_name = %s
           AND udt_name = 'jsonb'
        """,
        [table, column],
    )
    if not cr.fetchone():
        return
    cr.execute(
        """
        UPDATE {table}
           SET {column} = (
                SELECT jsonb_object_agg(
                    key,
                    to_jsonb(replace(value #>> '{{}}', %s, %s))
                )
                  FROM jsonb_each({column})
           )
         WHERE {column} IS NOT NULL
           AND {column}::text LIKE %s
        """.format(table=table, column=column),
        [old, new, '%%%s%%' % old],
    )


def drop_legacy_allowed_ips_view(cr):
    cr.execute(
        """
        SELECT res_id
          FROM ir_model_data
         WHERE module = %s
           AND model = 'ir.ui.view'
           AND name = %s
        """,
        [_IP_MODULE, _OLD_IP_VIEW_XMLID],
    )
    view_ids = [row[0] for row in cr.fetchall() if row[0]]
    if not view_ids:
        return
    cr.execute("DELETE FROM ir_ui_view WHERE id IN %s", [tuple(view_ids)])
    cr.execute(
        """
        DELETE FROM ir_model_data
         WHERE module = %s
           AND model = 'ir.ui.view'
           AND name = %s
        """,
        [_IP_MODULE, _OLD_IP_VIEW_XMLID],
    )
    _logger.info(
        "isy_upgrade: removed leftover %s.%s view(s) %s",
        _IP_MODULE,
        _OLD_IP_VIEW_XMLID,
        view_ids,
    )


def rewrite_legacy_allowed_ips_arch(cr):
    _replace_jsonb_xml(cr, 'ir_ui_view', 'arch_db', 'name="allowed_ips"', 'name="allowed_ip_ids"')
    _replace_jsonb_xml(cr, 'ir_ui_view', 'arch_db', "name='allowed_ips'", "name='allowed_ip_ids'")
    if cr.rowcount:
        _logger.info("isy_upgrade: renamed leftover allowed_ips fields in ir.ui.view")


def drop_stale_allowed_ips_fields(cr):
    cr.execute(
        """
        DELETE FROM ir_model_data
         WHERE module = %s
           AND model = 'ir.model.fields'
           AND name IN ('field_res_users__allowed_ips', 'field_allowed_ips__users_ip')
        """,
        [_IP_MODULE],
    )
    cr.execute(
        """
        DELETE FROM ir_model_fields
         WHERE (model = 'res.users' AND name = 'allowed_ips')
            OR (model = 'allowed.ips' AND name = 'users_ip')
        """
    )


_ACTION_TABLES = {
    'ir.actions.act_window': 'ir_act_window',
    'ir.actions.server': 'ir_act_server',
    'ir.actions.client': 'ir_act_client',
    'ir.actions.act_url': 'ir_act_url',
    'ir.actions.report': 'ir_act_report_xml',
}


def reclaim_xmlid(cr, module, xmlid_name, expected_model):
    """If an xmlid points at a different model, drop it (and the old record)."""
    cr.execute(
        """
        SELECT model, res_id
          FROM ir_model_data
         WHERE module = %s
           AND name = %s
        """,
        [module, xmlid_name],
    )
    row = cr.fetchone()
    if not row:
        return
    model, res_id = row
    if model == expected_model:
        return
    table = _ACTION_TABLES.get(model)
    if table and res_id:
        cr.execute("DELETE FROM %s WHERE id = %%s" % table, [res_id])
        cr.execute("DELETE FROM ir_actions WHERE id = %s", [res_id])
    cr.execute(
        """
        DELETE FROM ir_model_data
         WHERE module = %s
           AND name = %s
        """,
        [module, xmlid_name],
    )
    _logger.info(
        "isy_upgrade: reclaimed %s.%s from %s(%s) for %s",
        module,
        xmlid_name,
        model,
        res_id,
        expected_model,
    )


def prepare_create_customer_invoice(cr):
    reclaim_xmlid(
        cr,
        'create_customer_invoice',
        'action_create_invoice',
        expected_model='ir.actions.server',
    )


def prepare_access_restriction_by_ip(cr):
    drop_legacy_allowed_ips_view(cr)
    rewrite_legacy_allowed_ips_arch(cr)
    drop_stale_allowed_ips_fields(cr)


# journal_sequence still uses v17 account.account.company_id / deprecated.
_REPLACED_PAID_MODULES = ('journal_sequence', 'leave_sequence')
_JOURNAL_SEQUENCE_DOMAINS = {
    'suspense_account_id': "[('account_type', '=', 'asset_current')]",
    'payment_debit_account_id': "[('account_type', 'not in', ('asset_receivable', 'liability_payable'))]",
    'payment_credit_account_id': "[('account_type', 'not in', ('asset_receivable', 'liability_payable'))]",
}


def skip_replaced_paid_modules(cr):
    """Do not load paid modules that ISY replacements will install."""
    cr.execute(
        """
        DELETE FROM ir_ui_view
         WHERE id IN (
                SELECT res_id
                  FROM ir_model_data
                 WHERE module IN %s
                   AND model = 'ir.ui.view'
               )
        """,
        [_REPLACED_PAID_MODULES],
    )
    cr.execute(
        """
        DELETE FROM ir_model_data
         WHERE module IN %s
           AND model = 'ir.ui.view'
        """,
        [_REPLACED_PAID_MODULES],
    )
    cr.execute(
        """
        UPDATE ir_module_module
           SET state = 'uninstalled'
         WHERE name IN %s
           AND state IN ('installed', 'to upgrade', 'to remove')
        """,
        [_REPLACED_PAID_MODULES],
    )
    if cr.rowcount:
        _logger.info("isy_upgrade: marked %s uninstalled so ISY replacements can load", _REPLACED_PAID_MODULES)


_MISSING_ADDONS = (
    'pos_multi_currency',
    'bi_pos_order_note',
    'crnd_web_float_full_time_widget',
)

# Freeze the OWL webclient (rowno this.render()) or replaced by an ISY module.
_BROKEN_UI_ADDONS = (
    'rowno_in_tree',
    'odoo_web_login',
)

# v17 ir.asset paths whose files are gone or were renamed in the v19 modules.
_STALE_ASSET_PATHS = (
    '/pos_multi_currency/%',
    '/bi_pos_order_note/%',
    'bi_pos_order_note/%',
    '/rowno_in_tree/%',
    '/web_widget_timepicker/static/src/js/web_widget_timepicker.js',
    '/odoo_web_login/%',
    '/user_recent_log/static/src/js/custom_rpc.js',
    '/user_recent_log/static/src/js/user_menu_custom.js',
    '/password_security/static/src/js/signup_policy.js',
    '/password_security/static/src/js/password_gauge.js',
    # v17 view assets. The v19 module only ships static/src/js/services.
    '/web_notify/static/src/scss/webclient.scss',
    '/web_notify/static/src/js/web_client.js',
    '/web_notify/static/src/js/widgets/notification.js',
    # v17 view bundle. The file is commented out and is not in the manifest.
    # Manifest CSS is read from the module, not from these rows.
    '/mt_isy/%',
)

# Split out of mt_isy. The restored DB still marks mt_isy installed/to upgrade
# while these are uninstalled, so Odoo skips mt_isy and leftover ir.asset rows
# 500 the backend ("Addon mt_isy is not installed").
_MT_ISY_AUTO_INSTALL = (
    'isy_sync_powerschool_data',
    'isy_employee',
    'isy_hr_leave',
    'isy_hr_payroll',
    'isy_purchase',
    'isy_stock',
)

_POS_PRODUCT_RULES = (
    'product_template_restrict',
    'product_template_manager_restrict',
    'product_product_restrict',
    'product_product_manager_restrict',
)


def skip_missing_addons(cr):
    """Drop views/assets from addons that are gone from the addons path."""
    cr.execute(
        """
        DELETE FROM ir_ui_view
         WHERE id IN (
                SELECT res_id
                  FROM ir_model_data
                 WHERE module IN %s
                   AND model = 'ir.ui.view'
               )
        """,
        [_MISSING_ADDONS],
    )
    cr.execute(
        """
        DELETE FROM ir_model_data
         WHERE module IN %s
           AND model IN ('ir.ui.view', 'ir.asset')
        """,
        [_MISSING_ADDONS],
    )
    ensure_mt_isy_depends(cr)
    drop_stale_ir_assets(cr)
    skip_broken_ui_addons(cr)
    deactivate_unloaded_studio_move_automations(cr)
    hide_orphan_payroll_home_menus(cr)
    ensure_isy_user_product_restriction(cr)
    cr.execute(
        """
        UPDATE ir_module_module
           SET state = 'uninstalled'
         WHERE name IN %s
           AND state IN ('installed', 'to upgrade', 'to remove')
        """,
        [_MISSING_ADDONS],
    )
    if cr.rowcount:
        _logger.info("isy_upgrade: marked missing addon(s) %s uninstalled", _MISSING_ADDONS)


def ensure_isy_user_product_restriction(cr):
    """Paid user_product_restriction _search drops active_test and applies to
    Administrators, so archived products on the user form raise AccessError.
    The ISY overlay skips that for admins; reinstall it after a restore."""
    cr.execute(
        """
        UPDATE ir_module_module
           SET state = 'to install'
         WHERE name = 'isy_user_product_restriction'
           AND state = 'uninstalled'
           AND EXISTS (
                SELECT 1
                  FROM ir_module_module
                 WHERE name = 'user_product_restriction'
                   AND state IN ('installed', 'to upgrade', 'to install')
               )
        """
    )
    if cr.rowcount:
        _logger.info("isy_upgrade: queued isy_user_product_restriction for install")


def ensure_mt_isy_depends(cr):
    """Queue mt_isy's split modules before the registry is built.

    Odoo 19 ``-u all`` only schedules ``base``. ``button_upgrade`` then
    installs new dependencies of modules that are still ``installed``.
    A restored mt_isy is often already ``to upgrade``, so those dependencies
    are never queued and mt_isy is skipped. Name them here as well as reading
    ir_module_module_dependency, which may still be the v17 list when
    pre_upgrade.sql runs.
    """
    cr.execute(
        """
        UPDATE ir_module_module
           SET state = 'to install'
         WHERE name = ANY(%s)
           AND state = 'uninstalled'
        """,
        [list(_MT_ISY_AUTO_INSTALL)],
    )
    queued = cr.rowcount
    cr.execute(
        """
        UPDATE ir_module_module dep
           SET state = 'to install'
          FROM ir_module_module mt
          JOIN ir_module_module_dependency d ON d.module_id = mt.id
         WHERE mt.name = 'mt_isy'
           AND mt.state IN ('installed', 'to upgrade', 'to install')
           AND dep.name = d.name
           AND dep.state = 'uninstalled'
        """
    )
    queued += cr.rowcount
    if queued:
        _logger.info("isy_upgrade: queued %s mt_isy dependenc(ies) for install", queued)


def deactivate_pos_product_rules(cr):
    """pos_restrict product rules apply to every POS user, including Administrator.

    ``-u`` reloads the XML without an active flag, which turns them back on.
    Run this after that reload.
    """
    cr.execute(
        """
        UPDATE ir_rule
           SET active = false
         WHERE active = true
           AND id IN (
                SELECT res_id
                  FROM ir_model_data
                 WHERE module = 'pos_restrict'
                   AND name = ANY(%s)
               )
        """,
        [list(_POS_PRODUCT_RULES)],
    )
    if cr.rowcount:
        _logger.info("isy_upgrade: deactivated %s pos_restrict product rule(s)", cr.rowcount)


def drop_unloaded_mt_isy_assets(cr):
    """Drop leftover ir.asset rows when mt_isy will not be in the registry.

    Manifest CSS is read only for loaded addons. Orphan ir.asset rows are
    not, and fetching /mt_isy/static/... then raises.
    """
    cr.execute(
        """
        SELECT 1
          FROM ir_module_module mt
         WHERE mt.name = 'mt_isy'
           AND (
                mt.state NOT IN ('installed', 'to upgrade', 'to install')
             OR EXISTS (
                    SELECT 1
                      FROM ir_module_module_dependency d
                      JOIN ir_module_module dep ON dep.name = d.name
                     WHERE d.module_id = mt.id
                       AND dep.state NOT IN ('installed', 'to upgrade', 'to install')
                )
           )
        """
    )
    if not cr.fetchone():
        return
    cr.execute(
        """
        DELETE FROM ir_asset
         WHERE path LIKE '/mt_isy/%%'
            OR path LIKE 'mt_isy/%%'
        """
    )
    if cr.rowcount:
        drop_compiled_web_assets(cr)
        _logger.info("isy_upgrade: dropped %s mt_isy asset(s); module will not load", cr.rowcount)


def keep_moved_mt_isy_groups(cr):
    """Do not delete mt_isy groups that capex_opex_report replaced.

    The old xmlids are still what views and wizards call, and ir.model.access
    rows still point at those groups. Module cleanup otherwise deletes the
    group and the upgrade aborts on a foreign key.
    """
    cr.execute(
        """
        UPDATE ir_model_data
           SET noupdate = true
         WHERE module = 'mt_isy'
           AND model = 'res.groups'
           AND COALESCE(noupdate, false) = false
        """
    )
    if cr.rowcount:
        _logger.info("isy_upgrade: kept %s mt_isy group xmlid(s)", cr.rowcount)


def prepare_restored_database(cr):
    """Same fixes as pre_upgrade.sql, for -i/-u isy_upgrade."""
    keep_moved_mt_isy_groups(cr)
    ensure_mt_isy_depends(cr)
    ensure_isy_user_product_restriction(cr)
    drop_stale_ir_assets(cr)
    deactivate_pos_product_rules(cr)
    drop_unloaded_mt_isy_assets(cr)


def skip_broken_ui_addons(cr):
    """Uninstall UI addons that freeze /odoo menus on Odoo 19."""
    cr.execute(
        """
        DELETE FROM ir_ui_view
         WHERE id IN (
                SELECT res_id
                  FROM ir_model_data
                 WHERE module IN %s
                   AND model = 'ir.ui.view'
               )
        """,
        [_BROKEN_UI_ADDONS],
    )
    cr.execute(
        """
        DELETE FROM ir_model_data
         WHERE module IN %s
           AND model IN ('ir.ui.view', 'ir.asset')
        """,
        [_BROKEN_UI_ADDONS],
    )
    cr.execute(
        """
        UPDATE ir_module_module
           SET state = 'uninstalled'
         WHERE name IN %s
           AND state IN ('installed', 'to upgrade', 'to remove')
        """,
        [_BROKEN_UI_ADDONS],
    )
    if cr.rowcount:
        _logger.info("isy_upgrade: marked broken UI addon(s) %s uninstalled", _BROKEN_UI_ADDONS)
    drop_compiled_web_assets(cr)


def drop_compiled_web_assets(cr):
    """Force backend/frontend bundles to rebuild without leftover JS/CSS."""
    cr.execute(
        """
        DELETE FROM ir_attachment
         WHERE res_model = 'ir.ui.view'
           AND (
                name ILIKE 'web.assets_web%%'
             OR name ILIKE 'web.assets_frontend%%'
             OR name ILIKE 'web.assets_backend%%'
           )
        """
    )
    if cr.rowcount:
        _logger.info("isy_upgrade: dropped %s compiled web asset attachment(s)", cr.rowcount)


def hide_orphan_payroll_home_menus(cr):
    """Studio leftover root menus show on /odoo even though the same
    reports already live under Payroll → Reporting."""
    cr.execute(
        """
        UPDATE ir_ui_menu
           SET active = false
         WHERE active = true
           AND parent_id IS NULL
           AND (
                name->>'en_US' IN (
                    'Payslip Details',
                    'Payroll Variance Report'
                )
             OR name::text ILIKE '%%Payslip Details%%'
             OR name::text ILIKE '%%Payroll Variance Report%%'
           )
        """
    )
    if cr.rowcount:
        _logger.info(
            "isy_upgrade: hid %s leftover payroll menu(s) from the home page",
            cr.rowcount,
        )


def deactivate_unloaded_studio_move_automations(cr):
    """POS session close creates account.move; Studio domains on mt_isy
    fields crash when mt_isy is not in the registry."""
    cr.execute(
        """
        UPDATE base_automation
           SET active = false
         WHERE active = true
           AND model_name = 'account.move'
           AND (
                COALESCE(filter_pre_domain, '') ILIKE '%%x_studio%%'
             OR COALESCE(filter_domain, '') ILIKE '%%x_studio%%'
           )
        """
    )
    if cr.rowcount:
        _logger.info(
            "isy_upgrade: deactivated %s account.move Studio automation(s)",
            cr.rowcount,
        )


def drop_stale_ir_assets(cr):
    """Remove leftover ir.asset rows that point at missing files (breaks CSS compile)."""
    cr.execute(
        """
        DELETE FROM ir_asset
         WHERE path LIKE ANY(%s)
        """,
        [list(_STALE_ASSET_PATHS)],
    )
    deleted = cr.rowcount
    cr.execute(
        """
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
               )
        """
    )
    deleted += cr.rowcount
    if deleted:
        drop_compiled_web_assets(cr)
        _logger.info("isy_upgrade: dropped %s stale ir.asset row(s)", deleted)


def _set_field_domain(field, domain):
    """Odoo 19 stores field kwargs in a ReadonlyDict; replace it, do not mutate."""
    from odoo.tools.misc import ReadonlyDict

    field.domain = domain
    args = getattr(field, '_args__', None)
    if args is not None:
        field._args__ = ReadonlyDict({**args, 'domain': domain})


def patch_journal_sequence_account_domains():
    from odoo import fields

    try:
        from odoo.addons.journal_sequence.models.account_journal import AccountJournal
    except ImportError:
        _logger.info("isy_upgrade: journal_sequence is not on the addons path")
        return

    AccountJournal.suspense_account_id = fields.Many2one(
        comodel_name='account.account',
        check_company=True,
        ondelete='restrict',
        readonly=False,
        store=True,
        compute='_compute_suspense_account_id',
        string='Suspense Account',
        domain=_JOURNAL_SEQUENCE_DOMAINS['suspense_account_id'],
    )
    for fname in ('payment_debit_account_id', 'payment_credit_account_id'):
        field = getattr(AccountJournal, fname, None)
        if field is not None:
            _set_field_domain(field, _JOURNAL_SEQUENCE_DOMAINS[fname])
    _logger.info("isy_upgrade: replaced journal_sequence account field domains for Odoo 19")
