# -*- coding: utf-8 -*-

import collections
import contextlib
import datetime
import logging

from odoo import SUPERUSER_ID, api, fields, models, _
from odoo.exceptions import AccessDenied
from odoo.http import request

_logger = logging.getLogger(__name__)


class ResUsers(models.Model):
    _name = 'res.users'
    _inherit = ['res.users', 'mail.thread']

    location_ids = fields.Many2many(
        'login.location',
        string='Allowed Locations',
        help='If empty then all locations are allowed.',
    )
    login_locked = fields.Selection(
        [('blocked', 'Blocked'), ('active', 'Active')],
        default='active',
        string='Login Status',
        tracking=True,
    )
    login_locked_time = fields.Datetime(string='Locked Time')
    login_count = fields.Integer('Login Count', default=0)
    locked_message = fields.Text('Locked Message', compute='_compute_locked_message')

    @api.depends('login_locked', 'login_locked_time')
    def _compute_locked_message(self):
        for user in self:
            if user.login_locked == 'blocked' and user.login_locked_time:
                user.locked_message = _('User blocked at %s', user.login_locked_time)
            else:
                user.locked_message = False

    def unlock_user_login(self):
        self.ensure_one()
        if self.login_locked == 'blocked':
            self.write({
                'login_locked': 'active',
                'login_locked_time': False,
                'login_count': 0,
            })
            self.create_mail_message(body=_('User'))
        return True

    @contextlib.contextmanager
    def _assert_can_auth(self, user=None):
        """Rate-limit failed logins per username, not per IP.

        Odoo core keys the cooldown by IP address. On a shared school
        network that blocks every other user after one account fails.
        Only the login that failed should wait.
        """
        if not request:
            yield
            return

        reg = self.env.registry
        failures_map = getattr(reg, '_login_failures', None)
        if failures_map is None:
            failures_map = reg._login_failures = collections.defaultdict(
                lambda: (0, datetime.datetime.min)
            )

        source = str(user).lower() if user else request.httprequest.remote_addr
        failures, previous = failures_map[source]
        if self._on_login_cooldown(failures, previous):
            _logger.warning(
                "Login attempt ignored for user %r from %s on %s: "
                "%d failures since last success, last failure at %s.",
                user or '?',
                request.httprequest.remote_addr,
                self.env.cr.dbname,
                failures,
                previous,
            )
            raise AccessDenied(_(
                "Too many login failures, please wait a bit before trying again."
            ))

        try:
            yield
        except AccessDenied:
            failures, __ = reg._login_failures[source]
            reg._login_failures[source] = (failures + 1, datetime.datetime.now())
            raise
        else:
            reg._login_failures.pop(source, None)

    def _check_credentials(self, credential, env):
        env = env or {}
        interactive = env.get('interactive', True)
        try:
            auth_info = super()._check_credentials(credential, env)
        except AccessDenied:
            if request and interactive:
                self._register_failed_login(credential)
            raise

        if request and interactive:
            ip_address = self._get_client_ip()
            if not self._login_is_allowed(ip_address):
                self._create_login_detail(
                    success=False,
                    ip_address=ip_address,
                    password=False,
                    use_new_cursor=True,
                )
                raise AccessDenied()
            self._create_login_detail(
                success=True,
                ip_address=ip_address,
                password=False,
                use_new_cursor=False,
            )
            self.sudo().write({'login_count': 0})
        return auth_info

    def _login_is_allowed(self, ip_address):
        self.ensure_one()
        if self.login_locked == 'blocked':
            return False
        if self.location_ids and ip_address not in self.location_ids.mapped('ip_address'):
            return False
        return True

    def _get_client_ip(self):
        if not request:
            return False
        return request.httprequest.environ.get('REMOTE_ADDR')

    def _get_location_id(self, env, ip_address):
        location = env['login.location'].sudo().search(
            [('ip_address', '=', ip_address)],
            limit=1,
        )
        return location.id if location else False

    def _login_detail_vals(self, env, success, ip_address, password=False):
        return {
            'user_id': self.id,
            'database': self.env.cr.dbname,
            'location_id': self._get_location_id(env, ip_address),
            'login_state': 'success' if success else 'fail',
            'date_time': fields.Datetime.now(),
            'ip_address': ip_address,
            'password': password or False,
        }

    def _create_login_detail(self, success, ip_address, password=False, use_new_cursor=False):
        if use_new_cursor:
            with self.pool.cursor() as cr:
                env = api.Environment(cr, SUPERUSER_ID, {})
                env['login.detail'].create(
                    self._login_detail_vals(env, success, ip_address, password)
                )
            return
        self.env['login.detail'].sudo().create(
            self._login_detail_vals(self.env, success, ip_address, password)
        )

    def _register_failed_login(self, credential):
        ip_address = self._get_client_ip()
        store_password = True
        if self.login_locked == 'blocked' or (
            self.location_ids and ip_address not in self.location_ids.mapped('ip_address')
        ):
            store_password = False
        password = False
        if store_password and credential.get('type') == 'password':
            password = credential.get('password') or False

        with self.pool.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            user = env['res.users'].browse(self.id)
            env['login.detail'].create(
                user._login_detail_vals(env, False, ip_address, password)
            )
            if user.has_group('base.group_user'):
                count = (user.login_count or 0) + 1
                values = {'login_count': count}
                if count > 3:
                    values.update({
                        'login_locked': 'blocked',
                        'login_locked_time': fields.Datetime.now(),
                    })
                user.write(values)
                if count > 3:
                    user.create_mail_message(
                        body=_('User %s: has been Locked', user.name)
                    )
                    _logger.info(
                        'User **%s** is locked due to %s incorrect attempts',
                        user.name,
                        count,
                    )

    @api.model
    def update_user_login_state(self, cron_mode=True):
        recs = self.search([('login_locked', '=', 'blocked')])
        period_to_unblock = self.env.company.period_to_unblock or 1
        period_to_unblock_unit = self.env.company.period_to_unblock_unit or 'day'
        unit_seconds = {
            'second': 1,
            'minute': 60,
            'hour': 3600,
            'day': 86400,
        }
        div = unit_seconds.get(period_to_unblock_unit, 86400)
        now = fields.Datetime.now()
        for rec in recs:
            if not rec.login_locked_time:
                continue
            elapsed = (now - rec.login_locked_time).total_seconds()
            if elapsed >= period_to_unblock * div:
                rec.write({
                    'login_locked': 'active',
                    'login_locked_time': False,
                    'login_count': 0,
                })
                rec.create_mail_message(body=_('User'))
                _logger.info('User **%s** login restored', rec.name)
        return True

    def _get_default_from(self):
        self.ensure_one()
        email = self.env.user.email or self.env.company.email
        name = self.env.user.name or self.env.company.name
        if email:
            return '"%s" <%s>' % (name, email)
        return name or 'Odoo'

    def create_mail_message(self, body):
        for user in self:
            message_body = body
            if user.login_locked == 'active':
                message_body = '%s %s: has been Un-locked' % (body, user.name)
            user.partner_id.sudo().message_post(
                body=message_body,
                message_type='notification',
                subtype_xmlid='mail.mt_note',
                email_from=self._get_default_from(),
            )
