# -*- coding: utf-8 -*-
import logging
import time

from odoo import api, fields, models, _

_logger = logging.getLogger(__name__)

# Payslips confirmed before Odoo 19 used these states.
_LEGACY_PAYSLIP_STATE = {
    'done': 'validated',
    'verify': 'draft',
}
# Stay under the 120s request limit. Each payslip renders a PDF.
_PAYSLIP_EMAIL_BUDGET_SECONDS = 90
_PAYSLIP_EMAIL_MAX_TRIES = 3


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    isy_payslip_email_queued = fields.Boolean(
        string='Payslip Email Queued',
        copy=False,
        index=True,
        default=False,
    )
    isy_payslip_email_tries = fields.Integer(
        string='Payslip Email Attempts',
        copy=False,
        default=0,
    )

    @api.depends('state')
    def _compute_state_display(self):
        # Keep the list badge on the same state as the form statusbar.
        # Warnings stay on the payslip alert, not in place of Paid/Validated.
        for payslip in self:
            payslip.state_display = _LEGACY_PAYSLIP_STATE.get(payslip.state, payslip.state)

    @api.depends('employee_id.current_version_id', 'version_id.last_modified_date', 'date_from', 'done_date', 'state')
    def _compute_is_wrong_version(self):
        # done is the confirmed state used here. A missing done date must not be compared.
        confirmed = {'validated', 'paid', 'done'}
        for payslip in self:
            if payslip.state not in confirmed or not payslip.version_id:
                payslip.is_wrong_version = False
                payslip.has_wrong_data = False
                continue
            payslip.is_wrong_version = bool(
                payslip.employee_id
                and payslip.version_id != payslip.employee_id._get_version(date=payslip.date_from)
            )
            modified = payslip.version_id.last_modified_date
            payslip.has_wrong_data = bool(
                modified and payslip.done_date and modified > payslip.done_date
            )

    def action_send_payslip_email(self):
        return {
            'name': _('Send Payslip By Email'),
            'type': 'ir.actions.act_window',
            'res_model': 'isy.payslip.send.mail',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'active_model': 'hr.payslip',
                'active_ids': self.ids,
            },
        }

    def _cron_send_queued_payslip_emails(self):
        """Send queued payslip emails outside the web request.

        One click used to render every PDF in the same request. After 120
        seconds Odoo reloaded the server and rolled the batch back.
        """
        template = self.env.ref(
            'isy_hr_payroll.mail_template_payslip_send',
            raise_if_not_found=False,
        )
        if not template:
            return
        deadline = time.monotonic() + _PAYSLIP_EMAIL_BUDGET_SECONDS
        while time.monotonic() <= deadline:
            payslip = self.search(
                [('isy_payslip_email_queued', '=', True)],
                order='isy_payslip_email_tries, id',
                limit=1,
            )
            if not payslip:
                return
            if payslip.isy_payslip_email_tries >= _PAYSLIP_EMAIL_MAX_TRIES:
                payslip.isy_payslip_email_queued = False
                payslip.message_post(body=_(
                    'The payslip email was stopped after several attempts. Try this payslip again.'
                ))
                self.env.cr.commit()
                continue
            # Remember the attempt before the PDF starts. A server reload
            # during wkhtmltopdf then moves on to the next payslip.
            payslip.isy_payslip_email_tries += 1
            self.env.cr.commit()
            try:
                template.sudo().send_mail(payslip.id)
                payslip.isy_payslip_email_queued = False
                self.env.cr.commit()
            except Exception:
                _logger.exception('Could not email payslip %s', payslip.id)
                self.env.cr.rollback()
                self.env.invalidate_all()
                failed = self.browse(payslip.id)
                if failed.isy_payslip_email_tries >= _PAYSLIP_EMAIL_MAX_TRIES:
                    failed.isy_payslip_email_queued = False
                    failed.message_post(body=_(
                        'The payslip email could not be sent. Try this payslip again.'
                    ))
                self.env.cr.commit()
        if self.search_count([('isy_payslip_email_queued', '=', True)]):
            self.env.ref('isy_hr_payroll.ir_cron_payslip_send_mail')._trigger()
