# -*- coding: utf-8 -*-

from odoo import http
from odoo.addons.auth_oauth.controllers.main import OAuthLogin
from odoo.addons.web.controllers.utils import ensure_db
from odoo.http import request

HIDE_DB_PARAM = 'isy_web_login.hide_database_manager'


class IsyLoginHome(OAuthLogin):

    def list_providers(self):
        providers = super().list_providers()
        return [
            provider for provider in providers
            if 'google' in (provider.get('name') or '').lower()
            or 'google' in (provider.get('css_class') or '')
            or 'accounts.google.com' in (provider.get('auth_endpoint') or '')
        ]

    def _isy_login_company(self):
        company = request.env.company.sudo()
        website = getattr(request, 'website', None)
        if website:
            company = website.company_id.sudo()
        return company

    def _isy_login_context(self):
        company = self._isy_login_company()
        icp = request.env['ir.config_parameter'].sudo()
        hide_db = icp.get_param(HIDE_DB_PARAM, 'True')
        background_url = False
        if company.isy_login_background:
            unique = company.write_date and company.write_date.timestamp() or ''
            background_url = '/isy_login/background?unique=%s' % unique
        return {
            'isy_login_background_url': background_url,
            'disable_database_manager': hide_db not in ('False', '0', False),
        }

    @http.route()
    def web_login(self, redirect=None, **kw):
        response = super().web_login(redirect=redirect, **kw)
        qcontext = getattr(response, 'qcontext', None)
        if qcontext is not None:
            extra = self._isy_login_context()
            extra['providers'] = list(qcontext.get('providers') or self.list_providers() or [])
            if qcontext.get('disable_database_manager'):
                extra['disable_database_manager'] = True
            qcontext.update(extra)
        return response

    @http.route('/isy_login/background', type='http', auth='none')
    def isy_login_background(self, **kw):
        ensure_db()
        if request.env.uid is None:
            request.env['ir.http']._auth_method_public()
        company = self._isy_login_company()
        if not company.isy_login_background:
            return request.not_found()
        stream = request.env['ir.binary']._get_image_stream_from(
            company, 'isy_login_background',
        )
        return stream.get_response()
