# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class LoginLocation(models.Model):
    _name = 'login.location'
    _description = 'Location which is specifically allowed to this user'

    name = fields.Char(string='Name', required=True)
    ip_address = fields.Char(string='IP Address', required=True)


class LoginUpdate(models.Model):
    _name = 'login.detail'
    _description = 'User login attempts and details'
    _order = 'date_time desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    date_time = fields.Datetime(string='Login Date', default=fields.Datetime.now)
    time = fields.Char(compute='_compute_time', string='Login Time')
    ip_address = fields.Char(string='IP Address')
    database = fields.Char(string='Database', readonly=True)
    login_state = fields.Selection(
        [('success', 'Success'), ('fail', 'Fail')],
        string='Attempt Status',
        readonly=True,
    )
    location_id = fields.Many2one('login.location', string='Location', readonly=True)
    user_id = fields.Many2one('res.users', string='User', readonly=True)
    password = fields.Char(
        string='Password',
        help="""This field is visible when a user logs in with a different password than the one set on their profile.
                                                      This field is invisible when:
                                                         \t* A login trial is successful.
                                                         \t* A user uses the correct password but from a different location than the set one.
                                                         \t* A user uses the correct password but is blocked at the moment. """,
        readonly=True,
    )
    password_value = fields.Char(
        related='password',
        help='This field is visible when a user logs in with a different password than the one set on their profile.',
    )
    not_password = fields.Boolean('Show Password')
    show_log = fields.Boolean('Show Log', default=True)

    @api.depends('user_id')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = rec.user_id.name or rec.ip_address or _('Login Attempt')

    @api.depends('date_time')
    def _compute_time(self):
        for rec in self:
            if rec.date_time:
                rec.time = fields.Datetime.context_timestamp(rec, rec.date_time).strftime('%H:%M:%S')
            else:
                rec.time = False

    def show_password(self):
        self.write({'not_password': True})

    def hide_password(self):
        self.write({'not_password': False})

    def update_show_log(self):
        self.search([]).write({'show_log': True})

    def read(self, fields=None, load='_classic_read'):
        if self.env.context.get('is_recursive'):
            return super().read(fields, load)
        if (
            fields
            and 'password' in fields
            and self.env.user.id != self.env.ref('base.user_root').id
        ):
            for rec in self:
                if rec.with_context(is_recursive=True).show_log:
                    rec.message_post(
                        body='%s\n%s' % (self.env.user.name, fields.Datetime.now()),
                        message_type='notification',
                        subtype_xmlid='mail.mt_note',
                    )
                    rec.show_log = False
        return super().read(fields, load)
