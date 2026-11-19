# -*- coding: utf-8 -*-
from odoo import models, fields, api, _, SUPERUSER_ID
from odoo.exceptions import UserError, ValidationError
from odoo.tools import email_split
from odoo.tools import html2plaintext
from odoo.addons.mail.models import mail_template
import datetime
from pytz import timezone
import logging
_logger = logging.getLogger(__name__)


class ISYTechnologyRequest(models.Model):
    _name = 'isy.technology.request'
    _description = 'Technology Request'
    _inherit = ['mail.thread', 'isy.ticketing.url.mixin']

    name = fields.Char(string="Request ID", readonly=True, required=True, copy=False, default='New')
    subject = fields.Char(string="Subject")
    body = fields.Html(string="Description")
    assign_person = fields.Many2one("hr.employee", string="Assign Person")
    assign_date = fields.Date(string="Assign Date", readonly=True, store=True, compute="_get_assign_date")
    state = fields.Selection([('draft', 'Draft'), ('request_for_approval', 'Waiting for Approval'), ('approved', 'Approved'), ('rejected', 'Rejected'), ('progress', 'Pending Resolution'), ('done', 'Done'), ('cancelled', 'Cancelled')], string="State", default='request_for_approval')
    resolved_date = fields.Date(string="Resolved Date")
    request_person_email = fields.Char(string="Request Person Email", related='request_person.work_email')
    request_person = fields.Many2one('hr.employee', string="Request Person")
    resolution_description = fields.Text(string="Resolution Description")
    key_type = fields.Selection([('technology', 'Technology Requests')], default='technology')
    from_email = fields.Boolean(string="Email Tickets (?)", default=False)
    special_note = fields.Text(string="Note")
    next_reminder = fields.Date(string="Last Reminder")
    parent_id = fields.Many2one('isy.ticketing.requests', string="Ref Request#")
    location_id = fields.Many2one('stock.location', string='Resource/Location', domain=[('usage','=','internal'),('location_id','!=',False)])
    event_date = fields.Date(string='Event Date')
    before_starttime = fields.Selection([('00', '00'), ('15', '15'), ('30', '30'), ('45', '45')], string="Before Start Time (Mins)", default="00")
    start_time = fields.Float(string='Start Time', default=0.000)
    start_time_str = fields.Char(
        string="Start Time (HH:MM)",
        compute="_compute_start_time_str"
    )

    @api.depends('start_time')
    def _compute_start_time_str(self):
        for rec in self:
            if rec.start_time:
                hours = int(rec.start_time)
                minutes = round((rec.start_time - hours) * 60)
                rec.start_time_str = f"{hours:02d}:{minutes:02d}"
            else:
                rec.start_time_str = ""

    def _check_event_date_start_time_end_time(self, event_date, start_time):
        user_tz = self.env.user.tz or 'UTC'
        now = fields.Datetime.context_timestamp(self, fields.Datetime.now()).astimezone(timezone(user_tz))
        current_time_float = now.hour + now.minute / 60.0
        today_date = str(fields.Date.today())
        if not event_date:
            raise ValidationError(_("Event Date is required!"))

        event_date = str(event_date)
        if event_date < today_date:
            raise ValidationError(_("Event Date must be after or equal current date!"))
        if event_date == today_date and start_time > 0 and start_time < current_time_float:
            raise ValidationError(_("Start Time must be after current time!"))

    def _technology_request_reminder(self):
        _logger.info("==================Reminder Checking For Technologpy Request Started!========================")
        from pytz import timezone
        now_utc = datetime.datetime.now(timezone('UTC'))
        now_myanmar = now_utc.astimezone(timezone('Asia/Yangon'))
        office_start = now_myanmar.replace(hour=7, minute=30, second=0, microsecond=0)
        office_end = now_myanmar.replace(hour=16, minute=00, second=0, microsecond=0)

        if now_myanmar >= office_start and now_myanmar <= office_end and now_myanmar.date().strftime("%A") not in ['Saturday', 'Sunday']:
            obj_reminders = self.search([('state', '=', 'draft')])
            for obj_reminder in obj_reminders:
                if obj_reminder.create_date == obj_reminder.write_date:
                    diff = fields.Datetime.now() - obj_reminder.create_date
                    seconds_in_day = 24 * 60 * 60
                    diff_seconds = diff.days * seconds_in_day + diff.seconds
                    diff_hours = diff_seconds / 3600

                    if diff_hours > 1:
                        if obj_reminder.next_reminder and obj_reminder.next_reminder == fields.Datetime.now().date():
                            _logger.info("==================SendReminderAction(No action within a day after reminder)========================")
                            _logger.info("==================SendReminder========================")
                            template = self._get_related_email_template('technology', 'reminder')
                            self.env['mail.template'].browse(template.id).sudo().send_mail(obj_reminder.id)
                            #update next reminder
                            self.env.cr.execute("""update isy_technology_request set next_reminder='""" + str(fields.Datetime.now().date() + datetime.timedelta(1)) + """' where id=""" + str(obj_reminder.id))
                        elif not obj_reminder.next_reminder:
                            _logger.info("==================SendReminderAction(No action within 1 hour)========================")
                            template = self._get_related_email_template('technology', 'reminder')
                            self.env['mail.template'].browse(template.id).sudo().send_mail(obj_reminder.id)
                            #update next reminder
                            self.env.cr.execute("""update isy_technology_request set next_reminder='""" + str(fields.Datetime.now().date() + datetime.timedelta(1)) + """' where id=""" + str(obj_reminder.id))
                else:
                    #update blank at next reminder.
                    _logger.info("==================No more reminder for ticket========================")
                    self.env.cr.execute("""update isy_technology_request set next_reminder=Null where id=""" + str(obj_reminder.id))
            self.env.cr.commit()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._check_event_date_start_time_end_time(vals.get('event_date'), vals.get('start_time'))
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('isy.ticketing.requests.technology') or 'New'
            if not vals.get('request_person'):
                obj_emp = self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1)
                vals['request_person'] = obj_emp.id
                vals['request_person_email'] = obj_emp.work_email
            if vals.get('assign_person'):
                if self.env.user.has_group('base.group_portal') and not self.env.user.portal_technology_request_user:
                    raise UserError("You don't have access to add assign person! Please contact OdooAdmin.")

        records = super().create(vals_list)
        for result in records:
            self.sudo().add_follower(result)
            template = self._get_related_email_template(result.key_type, 'received')
            if template:
                template.sudo().send_mail(result.id)
        return records

    def write(self, vals):
        if 'event_date' in vals or 'start_time' in vals:
            event_date = vals.get('event_date', self.event_date)
            start_time = vals.get('start_time', self.start_time)
            self._check_event_date_start_time_end_time(event_date, start_time)

        if vals.get('assign_person'):
            if self.env.user.has_group('base.group_portal') and not self.env.user.portal_technology_request_user:
                raise UserError("You don't have access to add assign person! Please contact OdooAdmin.")
        result = super(ISYTechnologyRequest, self).write(vals)
        return result

    def add_follower(self, record):
        partner_ids = []
        channel = self.env['discuss.channel'].search([('key_type', '=', record.key_type)], limit=1)
        if channel:
            partner_ids.extend(channel.channel_partner_ids.ids)
        if record.parent_id and record.parent_id.create_uid.partner_id:
            partner_ids.append(record.parent_id.create_uid.partner_id.id)
        partner_ids = [
            pid for pid in dict.fromkeys(partner_ids)
            if pid and pid not in record.message_partner_ids.ids
        ]
        if partner_ids:
            record.message_subscribe(partner_ids=partner_ids)

    def _get_related_email_template(self, check_key_type, val):
        template = self.env.ref('isy_ticketing.blank_template')
        if val == 'received':
            template = self.env.ref('isy_ticketing.tech_request_received')
        elif val == 'approved':
            template = self.env.ref('isy_ticketing.tech_request_approved')
        elif val == 'done':
            template = self.env.ref('isy_ticketing.tech_request_resolved')
        elif val == 'progress':
            template = self.env.ref('isy_ticketing.tech_request_assigned')
        elif val == 'rejected':
            template = self.env.ref('isy_ticketing.tech_request_rejected')
        elif val == 'cancelled':
            template = self.env.ref('isy_ticketing.tech_request_cancelled')
        elif val == 'reminder':
            template = self.env.ref('isy_ticketing.tech_request_reminder')
        return template

    def get_emails_list(self):
        email_ids = ''
        for partner in self.message_partner_ids:
            email_ids += str(partner.email) + ','
        email_ids += str(self.request_person_email)
        return email_ids

    @api.model
    def message_new(self, msg_dict, custom_values=None):
        if custom_values is None:
            custom_values = {}
        #name
        msg_subject = msg_dict.get('subject', '')
        #body
        msg_body = msg_dict.get('body', '')
        #request_person_email
        email_address = email_split(msg_dict.get('email_from', False))[0]
        employee_id = self.env['hr.employee'].search([('work_email', '=', email_address)])

        custom_values.update({
            'name': 'New',
            'subject': msg_subject,
            'body': msg_body,
            'request_person_email': email_address,
            'request_person': employee_id and employee_id.id or False,
            'from_email': True
        })
        return super(ISYTechnologyRequest, self).message_new(msg_dict, custom_values)

    def reopen_request(self):
        for rec in self:
            template = self._get_related_email_template(rec.key_type, 'received')
            self.env['mail.template'].browse(template.id).sudo().send_mail(rec.id)
            rec.state = 'draft'

    def request_for_approval(self):
        for rec in self:
            rec.state = "request_for_approval"

    def request_cancelled(self):
        for rec in self:
            rec.state = "cancelled"
            template = rec._get_related_email_template(rec.key_type, 'cancelled')
            rec.env['mail.template'].browse(template.id).send_mail(rec.id)

    def approve_request(self):
        for rec in self:
            rec.state = "approved"
            template = rec._get_related_email_template(rec.key_type, 'approved')
            rec.env['mail.template'].browse(template.id).send_mail(rec.id)

    def reject_request(self):
        for rec in self:
            rec.state = "rejected"
            template = rec._get_related_email_template(rec.key_type, 'rejected')
            rec.env['mail.template'].browse(template.id).send_mail(rec.id)

    def done_request(self):
        for rec in self:
            if not self.env.user.has_group('isy_ticketing.group_tyr_user'):
                if not self.env.user.has_group('isy_ticketing.group_tyr_manager'):
                    if not self.env.user.portal_technology_request_user:
                        raise UserError("You don't have access to do this! Please contact odooadmin.")

            if not rec.resolution_description:
                raise UserError('Please fill resolution description')

            rec.resolved_date = fields.Datetime.now().date()
            rec.state = "done"
            template = rec._get_related_email_template(rec.key_type, 'done')
            rec.env['mail.template'].browse(template.id).send_mail(rec.id)

    def progress_request(self):
        for rec in self:
            if not self.env.user.has_group('isy_ticketing.group_tyr_user'):
                if not self.env.user.has_group('isy_ticketing.group_tyr_manager'):
                    if not self.env.user.portal_technology_request_user:
                        raise UserError("You don't have access to do this! Please contact OdooAdmin.")
            if not rec.assign_person:
                employee = self.env.user.sudo().employee_id or self.env['hr.employee'].sudo().search(
                    [('user_id', '=', self.env.user.id)], limit=1
                )
                if not employee:
                    raise UserError(_(
                        "No employee is linked to your user. Ask an administrator to set the Related User on your employee record."
                    ))
                rec.assign_person = employee.id
            rec.state = "progress"
            template = rec._get_related_email_template(rec.key_type, 'progress')
            rec.env['mail.template'].browse(template.id).send_mail(rec.id)

    @api.depends("assign_person")
    def _get_assign_date(self):
        for rec in self:
            rec.assign_date = fields.Datetime.now().date() if rec.assign_person else False
