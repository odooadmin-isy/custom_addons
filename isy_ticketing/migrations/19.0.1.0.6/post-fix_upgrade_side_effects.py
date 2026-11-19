# -*- coding: utf-8 -*-

import json
import re

from psycopg2.extras import Json

_OLD_HREF = re.compile(
    r't-attf-href="https://sas\.isyedu\.org/web#id=\{\{\s*object\.id\s*\}\}[^"]*"',
    re.I,
)

_TEMPLATE_FS = {
    'blank_template': 'isy_ticketing/data/mail_template/blank_template.xml',
    'mr_': 'isy_ticketing/data/mail_template/facility_request.xml',
    'new_tyr_': 'isy_ticketing/data/mail_template/technology_request.xml',
    'tyr_': 'isy_ticketing/data/mail_template/technology_request.xml',
    'ser_': 'isy_ticketing/data/mail_template/schedule_request.xml',
    'tnr_': 'isy_ticketing/data/mail_template/transportation_request.xml',
    'alr_': 'isy_ticketing/data/mail_template/audio_visual_request.xml',
}


def _template_fs_for(xmlid_name):
    if xmlid_name in _TEMPLATE_FS:
        return _TEMPLATE_FS[xmlid_name]
    for prefix in ('new_tyr_', 'mr_', 'tyr_', 'ser_', 'tnr_', 'alr_'):
        if xmlid_name.startswith(prefix):
            return _TEMPLATE_FS[prefix]
    return False


def migrate(cr, version):
    # Keep cron-owned server actions. Upgrading isy_ticketing also upgrades
    # mt_isy, which still owns the payroll cron's inherited ir.actions.server
    # xmlid and would try to unlink it.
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

    # email_template_qweb hides body_html unless body_type is qweb.
    # v17 stored jinja2, so the form looks like the body disappeared.
    cr.execute("""
        UPDATE mail_template
           SET body_type = 'qweb'
         WHERE body_type = 'jinja2'
    """)

    cr.execute("""
        SELECT t.id, d.name, t.body_html, t.template_fs
          FROM mail_template t
          JOIN ir_model_data d
            ON d.model = 'mail.template'
           AND d.res_id = t.id
           AND d.module = 'isy_ticketing'
    """)
    rows = cr.fetchall()
    for template_id, xmlid_name, body_html, template_fs in rows:
        updates = {}
        new_fs = _template_fs_for(xmlid_name)
        if new_fs and template_fs != new_fs:
            updates['template_fs'] = new_fs

        if body_html:
            data = body_html if isinstance(body_html, dict) else json.loads(body_html)
            changed = False
            new_data = {}
            for lang, html in data.items():
                if not html:
                    new_data[lang] = html
                    continue
                new_html = _OLD_HREF.sub(
                    't-att-href="object.get_record_url()"',
                    html,
                )
                new_data[lang] = new_html
                if new_html != html:
                    changed = True
            if changed:
                updates['body_html'] = Json(new_data)

        if not updates:
            continue
        assignments = []
        params = []
        for column, value in updates.items():
            assignments.append('%s = %%s' % column)
            params.append(value)
        params.append(template_id)
        cr.execute(
            'UPDATE mail_template SET %s WHERE id = %%s'
            % ', '.join(assignments),
            params,
        )
