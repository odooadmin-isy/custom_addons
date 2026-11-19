# -*- coding: utf-8 -*-

import re

from odoo import SUPERUSER_ID, api


_OLD_HREF = re.compile(
    r't-attf-href="https://sas\.isyedu\.org/web#id=\{\{object\.id\}\}[^"]*"'
)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    xmlids = env['ir.model.data'].search([
        ('module', '=', 'isy_ticketing'),
        ('model', '=', 'mail.template'),
    ])
    for xmlid in xmlids:
        template = env['mail.template'].browse(xmlid.res_id)
        if not template.exists() or not template.body_html:
            continue
        new_body = _OLD_HREF.sub(
            't-att-href="object.get_record_url()"',
            template.body_html,
        )
        if new_body != template.body_html:
            template.body_html = new_body
