# -*- coding: utf-8 -*-
from urllib.parse import urlparse

from odoo import api, models, tools


class Website(models.Model):
    _inherit = 'website'

    @api.model
    @tools.ormcache('domain_name', 'fallback')
    def _get_current_website_id(self, domain_name, fallback=True):
        # Odoo 19 can pass the full request URL (thread.url) here during
        # theme install. IDNA encoding then raises "label too long".
        domain_name = self._isy_host_for_website_match(domain_name)
        return super()._get_current_website_id(domain_name, fallback=fallback)

    def _isy_host_for_website_match(self, domain_name):
        domain_name = domain_name or ''
        if '://' in domain_name or '/' in domain_name:
            parsed = urlparse(domain_name if '://' in domain_name else f'//{domain_name}')
            domain_name = parsed.netloc or ''
        try:
            domain_name.encode('idna')
        except UnicodeError:
            domain_name = ''
        return domain_name
