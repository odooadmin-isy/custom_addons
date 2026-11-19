# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class IsyPayslipSendMail(models.TransientModel):
    _name = 'isy.payslip.send.mail'
    _description = 'Send Payslips by Email'

    payslip_count = fields.Integer(compute='_compute_payslip_count')

    @api.depends_context('active_ids')
    def _compute_payslip_count(self):
        count = len(self.env.context.get('active_ids') or [])
        for wizard in self:
            wizard.payslip_count = count

    def action_send(self):
        payslips = self.env['hr.payslip'].browse(self.env.context.get('active_ids'))
        if not payslips:
            raise UserError(_('Select at least one payslip.'))

        missing = payslips.filtered(lambda slip: not slip.employee_id.work_email)
        if missing:
            names = ', '.join(missing.mapped('employee_id.name'))
            raise UserError(_(
                'These employees have no work email, so the payslip cannot be sent: %s',
                names,
            ))

        # if not self.env['ir.mail_server'].sudo().search_count([('active', '=', True)]):
        #     raise UserError(_(
        #         'No outgoing mail server is configured, so Odoo tried localhost and the connection was refused. '
        #         'Add the school mail server under Settings → Technical → Email → Outgoing Mail Servers, then send again.'
        #     ))

        self.env.ref('isy_hr_payroll.mail_template_payslip_send')
        payslips.write({
            'isy_payslip_email_queued': True,
            'isy_payslip_email_tries': 0,
        })
        self.env.ref('isy_hr_payroll.ir_cron_payslip_send_mail')._trigger()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Payslip emails'),
                'message': _(
                    'Sending %(count)s payslip(s) in the background. Each payslip PDF is created on its own, so this screen will not stop the batch.',
                    count=len(payslips),
                ),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
