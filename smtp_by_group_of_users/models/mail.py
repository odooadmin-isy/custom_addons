# -*- coding: utf-8 -*-
# Copyright (C) 2018 Jupical Technologies Pvt. Ltd. <http://www.jupical.com>

from email.utils import formataddr

from odoo import SUPERUSER_ID, api, models


class MailMail(models.Model):
    _inherit = 'mail.mail'

    @api.model_create_multi
    def create(self, vals_list):
        mail_server = self._smtp_server_for_current_user()
        if mail_server:
            user = self.env.user
            from_email = mail_server.smtp_user or user.email_normalized or user.email or ''
            reply_email = user.partner_id.email or from_email
            email_from = formataddr((user.name or '', from_email)) if from_email else False
            reply_to = formataddr((user.name or '', reply_email)) if reply_email else False
            for vals in vals_list:
                vals.setdefault('mail_server_id', mail_server.id)
                if email_from:
                    vals.setdefault('email_from', email_from)
                if reply_to:
                    vals.setdefault('reply_to', reply_to)
        return super().create(vals_list)

    def _smtp_server_for_current_user(self):
        user = self.env.user
        if not user or user._is_public() or user.id == SUPERUSER_ID:
            return self.env['ir.mail_server']
        return self.env['ir.mail_server'].sudo().search(
            [('user_ids', 'in', user.id)],
            limit=1,
        )


class MailMessage(models.Model):
    _inherit = 'mail.message'

    @api.model_create_multi
    def create(self, vals_list):
        mail_server = self.env['mail.mail']._smtp_server_for_current_user()
        if mail_server:
            for vals in vals_list:
                vals.setdefault('mail_server_id', mail_server.id)
        return super().create(vals_list)
