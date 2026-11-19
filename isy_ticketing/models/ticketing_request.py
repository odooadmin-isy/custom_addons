# -*- coding: utf-8 -*-
import calendar
import json
import logging
from datetime import date, datetime, timedelta

from lxml import etree

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

from .constants import KEY_SELECTION_TYPE, STATES, CHECKLIST, REPEAT_TYPE

_logger = logging.getLogger(__name__)

class IsyTicketingRequests(models.Model):
    _name = 'isy.ticketing.requests'
    _description = 'ISY Ticketing Requests'
    _inherit = ['mail.thread', 'isy.ticketing.url.mixin']

    @api.model
    def fields_get(self, allfields=None, attributes=None):
        hide = [
            'building_id', 'stock_building_id', 'location_address', 'location_id',
            'stock_location_id', 'day_mon', 'day_tue', 'day_wed', 'day_thu',
            'day_fri', 'day_sat', 'day_sun',
        ]
        res = super().fields_get(allfields, attributes)
        for field in hide:
            if field in res:
                res[field]['selectable'] = False
        return res


    name = fields.Char(string='RequestID', readonly=True,
                                       required=True, copy=False, default='New',)
    request_type_id = fields.Many2one(
            'isy.request.type', string='Request Type', help='Choose your related request type.')
    building_id = fields.Many2one('isy.building', string='Building')
    location_id = fields.Many2one('isy.resources.locations', string='Resource/Location')
    location_address = fields.Char(string="Address", )
    
    #new building and location
    stock_building_id = fields.Many2one('stock.location', string='Building', domain=[('usage','=','internal'),('location_id','=',False)])
    stock_location_id = fields.Many2one('stock.location', string='Resource/Location')
    is_old_location = fields.Boolean(string='Is old location(?)', default=False)
    display_stock_building = fields.Char(string="Building", compute="_get_display_name",store=True) #,search=_name_search)
    display_stock_location = fields.Char(string="Resource/Location", compute="_get_display_name_location",store=True) #,search=_name_search_location)

    equipment_id = fields.Many2one('product.product', string='Equipments')
    due_date = fields.Date(string='Due')
    start_time = fields.Float(string='Start Time', default=0.000)
    end_time = fields.Float(string='End Time', default=0.000)
    description = fields.Text(string='Note')

    request = fields.Char(string='Request')
    user_ids = fields.Many2many('res.users', 'isy_ticketing_requests_res_users_rel',
                                                            'isy_ticketing_request_id', 'user_id', string="Assign Users")
    approver_ids = fields.Many2one('res.users', string="Appprover", readonly=True)
    resolved_date = fields.Datetime(string="Resolved Date")
    resolve_user_id = fields.Many2one('res.users', string="Resolver")
    state = fields.Selection(STATES, string='State', default='draft')
    resolution_description = fields.Text(string="Resolution Description")

    #transportation request field only
    date_from = fields.Datetime(string='From')
    date_to = fields.Datetime(string='To')
    pick_up_location = fields.Char(string="Pickup Location")
    dropoff_location = fields.Char(string="Dropoff Location")
    fleet = fields.Many2one('fleet.vehicle', string='Request Vehicle')
    reserved_fleet_id = fields.Many2one('fleet.reserved', invisible=1, copy=False)
    no_of_passengers = fields.Selection('_get_no_of_passengers', string="Number of Passengers")
    pick_up_at_dropoff_location = fields.Boolean(string='Pickup at dropoff location (?)', default=False)
    driver_id = fields.Many2one('res.users', string="Driver")
    is_driver_allocated = fields.Boolean("Is Driver Allocated(?)")
    before_starttime = fields.Selection([('00', '00'), ('15', '15'), ('30', '30'), ('45', '45')], string="Before Start Time (Mins)", default="00")
    rental_vehicle = fields.Char(string="Rental Vehicle Description")
    # configurable fields lists below:
    key_type = fields.Selection(
            KEY_SELECTION_TYPE, string='Master Requests Type', help='hidden field to control menu level')
    is_request = fields.Boolean(
            string='Is Request Enable(?)', help='To handle request show/hide', default=False)

    #schedule request fields only
    event_name = fields.Char(string='Event Name')
    schedule_start_date = fields.Date(string='Start')
    all_day = fields.Boolean(string="All Day(?)")
    repeat_type = fields.Selection(REPEAT_TYPE, string="Repeats", default="never", help="Never: not repeated. \n Daily: It will run daily start from the start date until date until.\nMonthly: It will run monthly from the start date until date until.")
    schedule_end_date = fields.Date(string="Date Until")
    day_mon = fields.Boolean(string="MON")
    day_tue = fields.Boolean(string="TUE")
    day_wed = fields.Boolean(string="WED")
    day_thu = fields.Boolean(string="THU")
    day_fri = fields.Boolean(string="FRI")
    day_sat = fields.Boolean(string="SAT")
    day_sun = fields.Boolean(string="SUN")
    groups_sponsoring_activity = fields.Char(string="Groups Sponsoring Activity")
    sponsor_1 = fields.Char(string="Sponsor/s 1")
    sponsor_2 = fields.Char(string="Sponsor/s 2")

    requests_details = fields.One2many('isy.ticketing.requests.details', 'ticket_id', string="Request Details")
    parent_id = fields.Many2one('isy.ticketing.requests', string="Ref Request#")
    cancellation_reason = fields.Text(string='Cancellation Reason')

    date_from_toshow = fields.Datetime(string='From Date (To Show)',compute='compute_date',store=True)
    date_to_toshow = fields.Datetime(string='To Date (To Show)',compute='compute_date',store=True)
    outside_visitor = fields.Boolean(string="Outside Visitor", default=False)
    visitor_form_url = fields.Char(string="Visitor Form URL",
        default=lambda self: self.env['ir.config_parameter'].sudo().get_param('isy.visitor_form_url', ''))

    attachment_1 = fields.Binary(string="Attachment 1", attachment=True)
    attachment_1_filename = fields.Char(string="Attachment 1 Filename")
    attachment_2 = fields.Binary(string="Attachment 2", attachment=True)
    attachment_2_filename = fields.Char(string="Attachment 2 Filename")
    attachment_3 = fields.Binary(string="Attachment 3", attachment=True)
    attachment_3_filename = fields.Char(string="Attachment 3 Filename")

    @api.onchange('description')
    def _onchange_description(self):
        if self.description:
            self._send_email_notification()
    
    def _send_email_notification(self):
        self.ensure_one()  # Ensure only one record is processed
        if not self.id:
            return  # Skip if the record is not yet saved
        # Retrieve the email template
        template = self._get_related_email_template(self.key_type, 'update')
        if template:
            # Send email with force_send to ensure immediate sending
            template.sudo().send_mail(self.id, force_send=True)
    

    def send_email_if_over_25_hours(self):
        # Get the current time
        
        current_time = fields.Datetime.now()
        # Find records created over 25 hours ago and still in 'draft' or 'waitingforapproval' state
        records_to_notify = self.search([
            ('create_date', '<', current_time - timedelta(hours=25)),
            ('state', 'in', ['draft', 'waitingconfirmation']),
            ('key_type', '=', 'maintenance')
            ])
        for record in records_to_notify:
            key = record.key_type
            if record.key_type == 'maintenance':
                # Send email to the appropriate person (approver, user, etc.)
                template = self._get_related_email_template(record.key_type, 'reminder')
                if template:
                    self.env['mail.template'].browse(template.id).sudo().send_mail(record.id)


    @api.depends('date_from','date_to')
    def compute_date(self):
        for rec in self:
            if rec.date_from and rec.date_to:
                rec.date_from_toshow = rec.date_from+timedelta(hours=6, minutes=30)
                rec.date_to_toshow = rec.date_to+timedelta(hours=6, minutes=30)

    @api.model
    def get_view(self, view_id=None, view_type='form', **options):
        res = super(IsyTicketingRequests, self).get_view(view_id=view_id, view_type=view_type, **options)
        ref_view_id = self.env.ref('isy_ticketing.isy_ticketing_form_transportaion')

        if view_type == 'form' and self._module == 'isy_ticketing' and view_id == ref_view_id.id:
            doc = etree.XML(res['arch'])
            if self.env.user.has_group('isy_ticketing.group_tnr_manager'):

                for field_name in ['fleet', 'rental_vehicle', 'request_type_id']:
                    nodes = doc.xpath(f"//field[@name='{field_name}']")
                    if nodes:
                        node = nodes[0]

                        # Remove 'readonly' XML attribute (very important!)
                        if 'readonly' in node.attrib:
                            del node.attrib['readonly']

                        # Update modifiers
                        modifiers = json.loads(node.get("modifiers", "{}"))
                        modifiers["readonly"] = False
                        node.set("modifiers", json.dumps(modifiers))

            res['arch'] = etree.tostring(doc, encoding='unicode')

        return res

    def clean_old_data(self):
        #unlink str(datetime.now().today())
        obj_old_recs = self.env['isy.resources.locations.reserved'].search([('date_to', '<', str(datetime.now().today()))])
        obj_old_recs.sudo().unlink()
        #change state str(datetime.now().today().date())
        obj_old_requests = self.env['isy.ticketing.requests'].search([('schedule_end_date', '<=', str(datetime.now().today())), ('key_type', '=', 'schedule'), ('state', '=', 'final_upcoming')])
        for obj_old_request in obj_old_requests:
            recs = self.env['isy.resources.locations.reserved'].search([('reserved_obj', '=', obj_old_request.id)])
            if not recs:
                obj_old_request.state = 'final_completed'

    def redirect_schedule_request(self):
        self.clean_old_data()
        form_id = self.env.ref('isy_ticketing.isy_ticketing_form_ser').id
        tree_id = self.env.ref('isy_ticketing.isy_ticketing_list_ser').id

        return {
                'name': 'Schedule Requests',
                'type': 'ir.actions.act_window',
                'view_mode': 'list,form',
                'domain': [('key_type', '=', 'schedule')],
                'context': {'default_key_type': 'schedule'},
                'res_model': 'isy.ticketing.requests',
                'view_id': tree_id,
                'views': [(tree_id, 'list'), (form_id, 'form')],
                'target': 'current'
        }

    def redirect_stationary_request(self):
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': self.env['isy.ticketing.config'].sudo().get_stationary_redirect_url(),
        }

    def allocate_driver(self):
        if self.state not in ('waitingfordriverassign','waitingforapproval','pendingresolution'):
            raise UserError(_("Allow only at WaitingForDriverAssign state"))
        user_ids = self.user_ids.ids
        if not self.env.user.has_group('isy_ticketing.group_tnr_manager'):
            if self.env.user.id not in user_ids:
                raise UserError(_("You are not in the assigned users!"))

        if not self.fleet:
            raise UserError(_("Please choose a vehicle."))
        self.fleet_reserved()
        wizard_form = self.env.ref('isy_ticketing.view_isy_driver_allocation', False)
        view_id = self.env['isy.driver.allocation']

        vals = {
            'name': False,
            'date_from': str(self.date_from),
            'date_to': str(self.date_to)
        }
        new = view_id.create(vals)

        if new.date_from and new.date_to:
            new.name = False
            driver_obj = self.env['res.users'].search([('portal_transportation_request_driver', '=', True)])
            for i in driver_obj:
                check_availability = True

                for each in i.reserved_time:
                    if not (self.date_from>=each.date_to or self.date_to<=each.date_from):
                        check_availability = False #busy
                        break
                    else:
                        check_availability = True
                i.sudo().write({'check_availability': check_availability})

        return {
                                'name': _('Driver Allocation'),
                                'type': 'ir.actions.act_window',
                                'res_model': 'isy.driver.allocation',
                                'res_id': new.id,
                                'view_id': wizard_form.id,
                                'view_mode': 'form',
                                'target': 'new',
                                'context': {},
                        }
        return True

    def _get_no_of_passengers(self):
        nop = 0
        no_of_passengers = []
        while nop < 25:
            nop += 1
            no_of_passengers.append((str(nop), nop))
        return no_of_passengers

    @api.onchange('request_type_id')
    def change_request_type(self):
        if self.request_type_id:
            self.is_request = True if self.request_type_id.is_request else False


    #new building and location on change
    @api.onchange('stock_building_id')
    def change_stock_building_id(self):
        if self.stock_building_id:
            self.stock_location_id = False
            return {'domain': {'stock_location_id': [('location_id', '=', self.stock_building_id.id)]}}
        else:
            self.stock_location_id = False
            return []

    @api.depends("building_id", "stock_building_id")
    def _get_display_name(self):
        for rec in self:
            if rec.building_id:
                rec.display_stock_building = rec.building_id.name
            else:
                rec.display_stock_building = rec.stock_building_id.name
    
    @api.depends("location_id", "stock_location_id")
    def _get_display_name_location(self):
        for rec in self:
            if rec.location_id:
                rec.display_stock_location = rec.location_id.name
            else:
                rec.display_stock_location = rec.stock_location_id.name

    #end new building and location on change

    @api.onchange('building_id')
    def change_building_id(self):
        if self.building_id:
            return {'domain': {'location_id': [('building_id', '=', self.building_id.id)]}}
        else:
            return []

    @api.onchange('location_id')
    def change_locatioN_id(self):
        if self.location_id.is_location == True:
            self.location_address = self.location_id.address
        else:
            self.location_address = ''

    def get_emails_list(self, val):
        email_ids = ''
        if self.key_type == 'maintenance':

            #only Maintenance Request Manager will receive email
            if val == 'mr_received':
                user_ids = self.env.ref('isy_ticketing.group_mr_manager').all_user_ids
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                return email_ids

            #only assign person will receive email
            elif val == 'mr_received_approved':
                user_ids = self.user_ids
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                email_ids += str(self.create_uid.partner_id.email)
                return email_ids

            #only request person and maintenance request manager will receive email
            elif val == 'mr_received_approved_resolved':
                user_ids = self.env.ref('isy_ticketing.group_mr_manager').all_user_ids
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                email_ids += str(self.create_uid.partner_id.email)
                return email_ids
            elif val == 'mr_cancelled':
                user_ids = self.env.ref('isy_ticketing.group_mr_manager').all_user_ids
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                email_ids += str(self.create_uid.partner_id.email)
                return email_ids
        elif self.key_type == 'schedule':
            if val == 'ser_received':
                user_ids = self.env.ref('isy_ticketing.group_ser_user').all_user_ids
                user_ids += self.env.ref('base.group_portal').all_user_ids.filtered(lambda l: l.portal_schedule_request_user == True)
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                return email_ids
            elif val == 'ser_received_approved':
                user_ids = self.env.ref('isy_ticketing.group_ser_user').all_user_ids
                user_ids += self.env.ref('base.group_portal').all_user_ids.filtered(lambda l: l.portal_schedule_request_user == True)
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                email_ids += str(self.create_uid.partner_id.email)
                return email_ids
            elif val == 'ser_cancelled':
                user_ids = self.env.ref('isy_ticketing.group_ser_user').all_user_ids
                user_ids += self.env.ref('base.group_portal').all_user_ids.filtered(lambda l: l.portal_schedule_request_user == True)
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                email_ids += str(self.create_uid.partner_id.email)
                return email_ids
        elif self.key_type == 'transportation':
            if val == 'tnr_received':
                user_ids = list(set(self.env.ref('isy_ticketing.group_tnr_user').all_user_ids)-set(self.env.ref('isy_ticketing.group_tnr_manager').all_user_ids))
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                return email_ids
            elif val == 'tnr_received_toapprove':
                user_ids = self.env.ref('isy_ticketing.group_tnr_manager').all_user_ids
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                return email_ids
            elif val == 'tnr_received_approved':
                user_ids = self.user_ids
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                email_ids += str(self.create_uid.partner_id.email)
                return email_ids
            elif val == 'tnr_driver_assign':
                user_ids = self.user_ids
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                email_ids += str(self.driver_id.partner_id.email)
                return email_ids
            elif val == 'tnr_driver_assign_requestor_info':
                email_ids = str(self.create_uid.partner_id.email)
                return email_ids
            elif val == 'tnr_received_approved_resolved':
                user_ids = self.env.ref('isy_ticketing.group_tnr_manager').all_user_ids
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                email_ids += str(self.create_uid.partner_id.email)
                return email_ids
            elif val == 'tnr_cancelled':
                user_ids = self.env.ref('isy_ticketing.group_tnr_user').all_user_ids # include John Whalen
                for user_id in user_ids:
                    if not user_id.partner_id.email == 'odooadmin@isyedu.org':
                        email_ids += str(user_id.partner_id.email) + ','
                email_ids += str(self.create_uid.partner_id.email)
                return email_ids
        else:
            for partner in self.message_partner_ids:
                email_ids += str(partner.email) + ','

            return email_ids

    def get_assign_users(self):
        str = ''
        if self.user_ids:
            for usr in self.user_ids:
                if len(self.user_ids) == 1:
                    str = usr.name
                else:
                    if not str:
                        str = usr.name + ','
                    else:
                        str += usr.name + ','
            return str

    def get_isy_ticketing_status(self):
        return dict(self._fields['state'].selection).get(self.state)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                if vals.get('key_type') == 'maintenance':
                    vals['name'] = self.env['ir.sequence'].next_by_code(
                        'isy.ticketing.requests.maintenance') or 'New'
                if vals.get('key_type') == 'planning':
                    vals['name'] = self.env['ir.sequence'].next_by_code(
                        'isy.ticketing.requests.planning') or 'New'
                if vals.get('key_type') == 'schedule':
                    vals['name'] = self.env['ir.sequence'].next_by_code(
                        'isy.ticketing.requests.schedule') or 'New'
                    if vals.get('all_day'):
                        vals['start_time'] = 0.05 * 60 * 60
                        vals['end_time'] = 23.916 * 60 * 60
                if vals.get('key_type') == 'transportation':
                    vals['name'] = self.env['ir.sequence'].next_by_code(
                        'isy.ticketing.requests.transportation') or 'New'

            if vals.get('key_type') == 'maintenance':
                user = self.env['res.users'].search([('email', '=', 'pnyein@isyedu.org')], limit=1)
                if user:
                    vals['user_ids'] = [(6, 0, [user.id])]

            if vals.get('key_type') == 'transportation':
                if not vals.get('start_time') or not vals.get('end_time') or vals.get('start_time') == 0 or vals.get('end_time') == 0:
                    raise UserError('Please choose Start Time (HH:MM) and End Time (HH:MM).')
                vals['state'] = 'waitingfordriverassign'
                vals['user_ids'] = list(
                    set(self.env.ref('isy_ticketing.group_tnr_user').all_user_ids.ids)
                    - set(self.env.ref('isy_ticketing.group_tnr_manager').all_user_ids.ids)
                )
            elif vals.get('key_type') == 'maintenance':
                vals['state'] = 'waitingconfirmation'
            else:
                vals['state'] = 'waitingforapproval'
            if vals.get('due_date') and vals.get('due_date') < str(fields.Datetime.now().date()):
                raise ValidationError(_("Due date must be after or equal current date!"))
            if vals.get('date_from') or vals.get('date_to'):
                if vals.get('date_from') < str(fields.Datetime.now()):
                    raise ValidationError(_("Date From must be after or equal current date!"))
                if vals.get('date_to') < str(fields.Datetime.now()):
                    raise ValidationError(_("Date To must be after or equal current date!"))
            if vals.get('schedule_start_date') and vals.get('schedule_start_date') < str(fields.Datetime.now().date()):
                raise ValidationError(_("Date From must be after or equal current date!"))

        records = super().create(vals_list)
        for result in records:
            self.sudo().add_follower(result)
            template = self._get_related_email_template(result.key_type, 'received')
            if template:
                template.sudo().send_mail(result.id)
            if result.key_type == 'schedule':
                result.resources_locations_reserved()
        return records

    def float_time_to_hours_minutes(self, float_time):
        hours = int(float_time)
        minutes = round((float_time - hours) * 60)
        return f"{hours:02d}:{minutes:02d}"


    def resources_locations_reserved(self):
        #Daily Avoid Sat, Sunday --> Improvement based on include weekends?
        #Monthly Allow all
        #Weekly allow all
        if self.start_time >= self.end_time:
            raise ValidationError("Start time must be before end time!")

        schedule_start_date = self.schedule_start_date
        schedule_end_date = self.schedule_end_date

        start_time_str = self.float_time_to_hours_minutes(self.start_time)
        end_time_str = self.float_time_to_hours_minutes(self.end_time)

        lst_reserved = []
        dict_reserved = {}
        if self.repeat_type == 'never':
            self._validate_avaiable(schedule_start_date, start_time_str, end_time_str)

            dict_reserved = {
                                                    'user': self.create_uid.id,
                                                    'date_from': str(schedule_start_date) + ' ' + start_time_str,
                                                    'date_to': str(schedule_start_date) + ' ' + end_time_str,
                                                    'reserved_obj': self.stock_location_id.id,
                                                    'request_id': self.id
                                            }
            lst_reserved.append(dict_reserved)
        elif self.repeat_type == 'daily':
            lst_dates = self.repeated_range_calculation(schedule_start_date, schedule_end_date, 'daily')
            for lst_date in lst_dates:
                dict_reserved = {
                                                        'user': self.create_uid.id,
                                                        'date_from': lst_date['datetime_start'],
                                                        'date_to':  lst_date['datetime_end'],
                                                        'reserved_obj': self.stock_location_id.id,
                                                        'request_id': self.id
                                                }
                lst_reserved.append(dict_reserved)
        elif self.repeat_type == 'weekly':
            lst_dates = self.repeated_range_calculation(schedule_start_date, schedule_end_date, 'weekly')
            for lst_date in lst_dates:
                dict_reserved = {
                                                        'user': self.create_uid.id,
                                                        'date_from': lst_date['datetime_start'],
                                                        'date_to':  lst_date['datetime_end'],
                                                        'reserved_obj': self.stock_location_id.id,
                                                        'request_id': self.id
                                                }
                lst_reserved.append(dict_reserved)

        elif self.repeat_type == 'monthly':
            end_date_of_month = calendar.monthrange(schedule_end_date.year, schedule_end_date.month)[1]
            if end_date_of_month != schedule_end_date.day:
                raise ValidationError(_("Date until must be end of the month!"))
            lst_dates = self.repeated_range_calculation(schedule_start_date, schedule_end_date, 'monthly')
            for lst_date in lst_dates:
                dict_reserved = {
                                                        'user': self.create_uid.id,
                                                        'date_from': lst_date['datetime_start'],
                                                        'date_to':  lst_date['datetime_end'],
                                                        'reserved_obj': self.stock_location_id.id,
                                                        'request_id': self.id
                                                }
                lst_reserved.append(dict_reserved)
        self.env['isy.resources.locations.reserved'].create(lst_reserved)

    def repeated_range_calculation(self, date1, date2, repeat_type):
        lst_date = []
        dist_date = {}
        day_avoid = [5, 6]
        start_time_str = self.float_time_to_hours_minutes(self.start_time)
        end_time_str = self.float_time_to_hours_minutes(self.end_time)

        if repeat_type == 'daily':
            for n in range(int((date2 - date1).days) + 1):
                append_date = date1 + timedelta(n)
                if append_date.weekday() not in day_avoid:
                    self._validate_avaiable(append_date, start_time_str, end_time_str)
                    dict_date = {
                            'datetime_start': str(append_date) + ' ' + str(start_time_str),
                            'datetime_end': str(append_date) + ' ' + str(end_time_str)
                    }
                    lst_date.append(dict_date)
        elif repeat_type == 'weekly':
            selected_day = []
            if self.day_mon:
                selected_day.append(0)
            if self.day_tue:
                selected_day.append(1)
            if self.day_wed:
                selected_day.append(2)
            if self.day_thu:
                selected_day.append(3)
            if self.day_fri:
                selected_day.append(4)
            if self.day_sat:
                selected_day.append(5)
            if self.day_sun:
                selected_day.append(6)

            for n in range(int((date2 - date1).days) + 1):
                append_date = date1 + timedelta(n)
                if append_date.weekday() in selected_day:
                    self._validate_avaiable(append_date, start_time_str, end_time_str)
                    dict_date = {
                            'datetime_start': str(append_date) + ' ' + str(start_time_str),
                            'datetime_end': str(append_date) + ' ' + str(end_time_str)
                    }
                    lst_date.append(dict_date)
        elif repeat_type == 'monthly':
            num_months = (date2.year - date1.year) * 12 + (date2.month - date1.month)
            for i in range(num_months + 1):
                after_inc_month = self.increase_month(date1, i)
                self._validate_avaiable(after_inc_month, start_time_str, end_time_str)
                dict_date = {
                        'datetime_start': str(after_inc_month) + ' ' + str(start_time_str),
                        'datetime_end': str(after_inc_month) + ' ' + str(end_time_str)
                }
                lst_date.append(dict_date)
        return lst_date

    def _validate_avaiable(self, append_date, start_time_str, end_time_str):
        obj_isy_rlr = self.env['isy.resources.locations.reserved']
        # date_from validation based on start_time and end_time
        obj_isy_rlr_recs = obj_isy_rlr.search([('reserved_obj', '=', self.stock_location_id.id), ('date_from', '>=', str(append_date) + ' ' + start_time_str), ('date_from', '<=', str(append_date) + ' ' + end_time_str)])
        if obj_isy_rlr_recs:
            raise ValidationError(_("Resource/Location [ %s ] is not available for your schedule start datetime!") % (self.stock_location_id.name,))
        # date_to validation based on start_time and end_time
        if not obj_isy_rlr_recs:
            obj_isy_rlr_recs = obj_isy_rlr.search([('reserved_obj', '=', self.stock_location_id.id), ('date_to', '>=', str(append_date) + ' ' + start_time_str), ('date_to', '<=', str(append_date) + ' ' + end_time_str)])
            if obj_isy_rlr_recs:
                raise ValidationError(_("Resource/Location [ %s ] is not available for your schedule start datetime!") % (self.location_id.name,))

        # start_time validation based on date_from and date_to
        if not obj_isy_rlr_recs:
            obj_isy_rlr_recs = obj_isy_rlr.search([('reserved_obj', '=', self.stock_location_id.id), ('date_from', '<=', str(append_date) + ' ' + start_time_str), ('date_to', '>=', str(append_date) + ' ' + start_time_str)])
            if obj_isy_rlr_recs:
                raise ValidationError(_("Resource/Location [ %s ] is not available for your schedule start datetime!") % (self.stock_location_id.name,))

        # end_time validation based on date_from and date_to
        if not obj_isy_rlr_recs:
            obj_isy_rlr_recs = obj_isy_rlr.search([('reserved_obj', '=', self.stock_location_id.id), ('date_from', '<=', str(append_date) + ' ' + end_time_str), ('date_to', '>=', str(append_date) + ' ' + end_time_str)])
            if obj_isy_rlr_recs:
                raise ValidationError(_("Resource/Location [ %s ] is not available for your schedule end datetime!") % (self.stock_location_id.name,))

    def increase_month(self, sourcedate, months):
        month = sourcedate.month - 1 + months
        year = sourcedate.year + month // 12
        month = month % 12 + 1
        day = min(sourcedate.day, calendar.monthrange(year, month)[1])
        return date(year, month, day)

    def write(self, vals):
        #maintenance validation
        if self.key_type == 'maintenance' and vals.get('description') and self.state not in ('resolved', 'cancelled') and not self.env.user.has_group('isy_ticketing.group_mr_manager'):
            raise UserError(_("Only Facility Manager Role can edit description"))
        elif self.key_type == 'maintenance' and vals.get('description') and self.state in ('resolved', 'cancelled'):
            raise UserError(_("Only Allow to edit except Resolved State and Cancelled State"))
        elif self.key_type == 'maintenance' and vals.get('before_starttime') and not self.env.user.has_group('isy_ticketing.group_mr_manager'):
            raise ValidationError(_("Only Maintenance Manager can edit setup time."))

        elif vals.get('user_ids') and not self.env.user.has_group('isy_ticketing.group_mr_manager') and self.state == 'waitingforapproval':
            raise ValidationError(_("Only Maintenance Manager can assign users"))
        #transportation validation
        elif self.key_type == 'transportation' and vals.get('fleet') and self.state not in ('resolved', 'cancelled') and not self.env.user.has_group('isy_ticketing.group_tnr_user'):
            if self.env.user.has_group('base.group_portal') and not self.env.user.portal_transportation_request_user:
                raise UserError(_("Only Transportation Manager Role can change vehicle."))
        elif self.key_type == 'transportation' and vals.get('no_of_passengers') and self.state not in ('resolved', 'cancelled') and not self.env.user.has_group('isy_ticketing.group_tnr_user'):
            raise UserError(_("Only Transportation Manager Role can change number of passengers."))
        elif self.key_type == 'transportation' and vals.get('rental_vehicle') and self.state not in ('resolved', 'cancelled') and not self.env.user.has_group('isy_ticketing.group_tnr_user'):
            if self.env.user.has_group('base.group_portal') and not self.env.user.portal_transportation_request_user:
                raise UserError(_("Only Transportation Manager Role can change."))
        elif self.key_type == 'transportation' and vals.get('rental_vehicle') and self.state in ('resolved', 'cancelled'):
            raise UserError(_("Only Allow to change except Resolved State and Cancelled State"))
        elif self.key_type == 'transportation' and vals.get('fleet') and self.state in ('resolved', 'cancelled'):
            raise UserError(_("Only Allow to change except Resolved State and Cancelled State"))
        elif self.key_type == 'transportation' and vals.get('no_of_passengers') and self.state in ('resolved', 'cancelled'):
            raise UserError(_("Only Allow to change except Resolved State and Cancelled State"))
        #others
        else:
            #remove old fleet reserved
            if self.key_type == 'transportation' and 'fleet' in vals.keys() and self.fleet.id:
                if vals.get('fleet')!=self.fleet.id:
                    self.reserved_fleet_id.unlink()
            result = super(IsyTicketingRequests, self).write(vals)
            if 'description' in vals:
                self._send_email_notification()
            if self.key_type == 'schedule' and all(item in CHECKLIST for item in [*vals.keys()]):
                self.env['isy.resources.locations.reserved'].search([('request_id', '=', self.id)]).sudo().unlink()
                self.resources_locations_reserved()
            if self.key_type == 'transportation':
                if (vals.get('start_time') or vals.get('end_time') or vals.get('schedule_start_date') or vals.get('schedule_end_date')):
                    if not self.env.user.has_group('isy_ticketing.group_tnr_user') and not self.env.user.portal_transportation_request_user:
                        raise UserError("You can request Transportation Manager<Pyi Nyein> to change date and time.")
                    if self.fleet:
                        self.fleet_reserved(reserved=True)
                    if self.driver_id:
                        self.driver_reserved()
                elif vals.get('fleet'):
                    self.fleet_reserved()
            self.add_follower(self)
            return result

    @api.model
    def get_view(self, view_id=None, view_type='form', **options):
        result = super(IsyTicketingRequests, self).get_view(view_id, view_type, **options)
        doc = etree.XML(result['arch'])
        director_id = int(self.env['ir.config_parameter'].sudo().get_param('isy.director', 191))
        if self._module == 'isy_ticketing' and self._name == 'isy.ticketing.requests' and self.env.user.id == director_id:
            for node in doc.xpath("//button[@name='resolve_process']"):
                node.set('invisible', "1")
                node.set('modifiers', '{"invisible": true}')

        result['arch'] = etree.tostring(doc, encoding='unicode')
        return result

    def add_follower(self, record):
        partner_ids = []
        if record.user_ids:
            partner_ids.extend(record.user_ids.mapped('partner_id').ids)
        if record.driver_id and record.driver_id.partner_id:
            partner_ids.append(record.driver_id.partner_id.id)
        channel = self.env['discuss.channel'].search([('key_type', '=', record.key_type)], limit=1)
        if channel:
            partner_ids.extend(channel.channel_partner_ids.ids)
        partner_ids = [
            pid for pid in dict.fromkeys(partner_ids)
            if pid and pid not in record.message_partner_ids.ids
        ]
        if partner_ids:
            record.message_subscribe(partner_ids=partner_ids)


    def approve_request(self):
        #no need because handle from view.

        if self.key_type == 'transportation':
            if not self.env.user.has_group('isy_ticketing.group_tnr_user') and not self.env.user.portal_transportation_request_user:
                raise UserError(_("Only Transportation Manager Role can request this approval."))
            if not self.fleet or not self.driver_id:
                raise UserError('You first need to assign Vehicle and Driver before request to approve.')
            
            template = self._get_related_email_template(self.key_type, 'tnr_received_toapprove')
            self.env['mail.template'].browse(template.id).sudo().send_mail(self.id)
        self.state = 'waitingforapproval'

    def confirm_process(self):
        #adding CCM approval stage for facility request
        if self.key_type == 'maintenance' and not (
            self.env.user.id == self.approver_ids.id or 
            self.env.user.has_group('isy_ticketing.group_mr_manager')
        ):
            raise UserError('You are not allowed to approve this facility request!')
            
        else:
            self.state = 'waitingforapproval'
            template = self._get_related_email_template(self.key_type, 'to_approve')
            self.env['mail.template'].browse(template.id).sudo().send_mail(self.id)
           
    def approve_process(self):
        #no need because handle from view.

        if not self.env.user.has_group('isy_ticketing.group_mr_manager') and self.key_type == 'maintenance':
            raise ValidationError(_("You do not have approval authorization"))
        if not self.env.user.has_group('isy_ticketing.group_tnr_manager') and self.key_type == 'transportation':
            raise ValidationError(_("You do not have approval authorization"))
        if not self.env.user.has_group('isy_ticketing.group_ser_manager') and self.key_type == 'schedule':
            if self.key_type == 'schedule' and not self.env.user.has_group('isy_ticketing.group_ser_user'):
                raise ValidationError(_("You do not have approval authorization"))

            #handle from view portal but portal user has different sub groups. So, check condition.
        if self.env.user.has_group('base.group_portal') and self.key_type == 'schedule' and not self.env.user.portal_schedule_request_user:
            raise ValidationError(_("You do not have approval authorization"))

        if not self.user_ids and self.key_type != 'schedule':
            raise UserError(_("Please assign to users before approve for this request."))

        self.state = 'pendingresolution' if self.key_type != 'schedule' else 'final_upcoming'
        template = self._get_related_email_template(self.key_type, 'approved')
        self.env['mail.template'].browse(template.id).sudo().send_mail(self.id)

        if self.key_type == 'schedule':
            self.create_related_request()

    def create_related_request(self):
        facility_objs = self.requests_details.filtered(lambda r: r.details_request_type == 'facility')

        fac_list = []
        before_starttime = '00'
        if facility_objs:
            fac_dict = {}
            fac_desc_note = "This is from Schedule Request by "+self.create_uid.name+" for "+self.event_name+"\n***************************************** "
            irlr_objs = self.env['isy.resources.locations.reserved'].search([('request_id', '=', self.id)])
            if self.description:
                fac_desc_note += "\nNote : "+self.description

            for irlr_obj in irlr_objs:                    
                fac_desc_note += "\nDate From : " + str(irlr_obj.date_from) + " To : " + str(irlr_obj.date_to) 
                
            count = 1
            for fo in facility_objs:
                before_starttime = fo.before_starttime if before_starttime == '00' and fo.before_starttime else '00'
                fac_desc_note += "\n" + "Description-" + str(count) + ": " + str(fo.name) + "\n" + "Qty For Description-" + str(count) + ": " + str(fo.qty)
                count += 1

            if before_starttime != '00':
                fac_desc_note += "\n\n" + "***Facility requests must be prepared and ready at least " + str(before_starttime) + " minutes prior to the scheduled start time."

            fac_dict.update(
                    {
                            'key_type': 'maintenance',
                            #need to make dynamic request type id remaining
                            'request_type_id': self.env['isy.request.type'].search([('key_type', '=', 'maintenance'), ('default_request', '=', True)])[0].id,
                            'stock_building_id': self.stock_building_id.id,
                            'stock_location_id': self.stock_location_id.id,
                            'description': fac_desc_note,
                            'due_date':  str(self.schedule_start_date),
                            'parent_id': self.id,
                            'before_starttime': before_starttime,

                    }
            )
            new_obj_fac = self.env['isy.ticketing.requests'].with_user(self.create_uid).sudo().create(fac_dict)

        technology_objs = self.requests_details.filtered(lambda r: r.details_request_type == 'technology')
        tech_list = []

        before_starttime = '00'
        if technology_objs:
            irlr_objs = self.env['isy.resources.locations.reserved'].search([('request_id', '=', self.id)])
            tech_dict = {}
            tech_desc_note = "This is from Schedule Request by "+self.create_uid.name+"<br/>***************************************** "
            if self.description:
                tech_desc_note += "<br/>Note : "+self.description

            for irlr_obj in irlr_objs:
                tech_desc_note += "<br/>Date From : " + str(irlr_obj.date_from) + " " + " To : " + str(irlr_obj.date_to) + "<br/>Location : " + str(irlr_obj.reserved_obj.complete_name)

            count = 1
            for fo in technology_objs:
                tech_desc_note += "<br/>" + "Description-" + str(count) + ": " + str(fo.name) + "<br/>" + "Qty For Description-" + str(count) + ": " + str(fo.qty)
                before_starttime = fo.before_starttime if before_starttime == '00' and fo.before_starttime else '00'
                count += 1

            if before_starttime != '00':
                tech_desc_note += "<br/><br/>" + "***Technology requests must be prepared and ready at least " + str(before_starttime) + " minutes prior to the scheduled start time."

            tech_dict.update(
                    {
                            #need to make dynamic request type id remaining
                            'key_type': 'technology',
                            'subject': self.event_name,
                            'body': tech_desc_note,
                            'request_person':  self.env['hr.employee'].search([('user_id', '=', self.create_uid.id)]).id,
                            'request_person_email': self.create_uid.login,
                            'parent_id': self.id,
                            'location_id': self.stock_location_id.id,
                            'event_date': self.schedule_start_date,
                            'start_time': self.start_time,
                            'before_starttime': before_starttime,
                    }
            )
            new_obj_tech = self.env['isy.technology.request'].with_user(self.create_uid).sudo().create(tech_dict)


    def _get_related_email_template(self, check_key_type, val):
        template = self.env.ref('isy_ticketing.blank_template')
        if check_key_type == 'maintenance':
            if val == 'received':
                template = self.env.ref('isy_ticketing.mr_received')
            elif val == 'to_approve':
                template = self.env.ref('isy_ticketing.mr_to_approve')
            elif val == 'approved':
                template = self.env.ref('isy_ticketing.mr_received_approved')
            elif val == 'resolved':
                template = self.env.ref('isy_ticketing.mr_received_approved_resolved')
            elif val == 'cancelled':
                template = self.env.ref('isy_ticketing.mr_cancelled')
            elif val == 'update':
                template = self.env.ref('isy_ticketing.mr_update')  
            elif val == 'reminder':
                template = self.env.ref('isy_ticketing.mr_reminder')

        if check_key_type == 'schedule':
            if val == 'received':
                template = self.env.ref('isy_ticketing.ser_received')
            elif val == 'approved':
                template = self.env.ref('isy_ticketing.ser_received_approved')
            elif val == 'cancelled':
                template = self.env.ref('isy_ticketing.ser_cancelled')
        if check_key_type == 'technology':
            if val == 'received':
                template = self.env.ref('isy_ticketing.tyr_received')
            elif val == 'approved':
                template = self.env.ref('isy_ticketing.tyr_received_approved')
            elif val == 'resolved':
                template = self.env.ref('isy_ticketing.tyr_received_approved_resolved')
        if check_key_type == 'transportation':
            if val == 'received': # waitingfordriverassign
                template = self.env.ref('isy_ticketing.tnr_received')
            elif val == 'tnr_received_toapprove':
                template = self.env.ref('isy_ticketing.tnr_received_toapprove')
            elif val == 'approved':
                template = self.env.ref('isy_ticketing.tnr_received_approved')
            elif val == 'resolved':
                template = self.env.ref('isy_ticketing.tnr_received_approved_resolved')
            elif val == 'assign':
                template = self.env.ref('isy_ticketing.tnr_driver_assign')
            elif val == 'assign_info':
                template = self.env.ref('isy_ticketing.tnr_driver_assign_requestor_info')
            elif val == 'cancelled':
                template = self.env.ref('isy_ticketing.tnr_cancelled')
        return template

    def resolve_process(self):
        if self.env.user.login != 'odooadmin@isyedu.org' and self.env.user.id not in self.user_ids.ids:
            raise UserError(_("You are not authorized to resolve this request."))
        if self.key_type == 'transportation' and self.is_driver_allocated == False and not self.driver_id:
            raise UserError(_("Please allocate driver first"))
        if self.state == 'pendingresolution' and not self.fleet and self.key_type == 'transportation':
            raise ValidationError(_("Please choose a vehicle."))
        _logger.debug("Ticketing Requests Resolve Wizard Start")
        wizard_form = self.env.ref('isy_ticketing.view_isy_ticketing_resolve_wizard', False)
        view_id = self.env['isy.ticketing.resolve.wizard']
        user_ids = self.user_ids.ids
        driver_id = self.driver_id.id
        state = self.state

        return {
                'name': _('Fill your resolution description!'),
                'type': 'ir.actions.act_window',
                'res_model': 'isy.ticketing.resolve.wizard',
                'view_id': wizard_form.id,
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'user_ids': user_ids,
                    'driver_id': driver_id,
                    'state': state,
                    'active_id': self.id
                },
        }

    def cancel_process(self):
        if not self.cancellation_reason and self.key_type in ('maintenance', 'transportation'):
            raise ValidationError(_("Please fill cancellation reason."))
        self.state = 'cancelled'

        if self.key_type == 'maintenance':
            template = self._get_related_email_template(self.key_type, 'cancelled')
            self.env['mail.template'].browse(template.id).sudo().send_mail(self.id)

        if self.key_type == 'transportation':
            if self.reserved_fleet_id:
                self.reserved_fleet_id.sudo().unlink()
            if self.driver_id:
                self.driver_id.reserved_time.search([('ticket_id', '=', self.id)]).sudo().unlink()
                self.driver_id.sudo().check_availability = True
            template = self._get_related_email_template(self.key_type, 'cancelled')
            self.env['mail.template'].browse(template.id).sudo().send_mail(self.id)

        if self.key_type == 'schedule':
            self.env['isy.resources.locations.reserved'].search([('request_id', '=', self.id)]).sudo().unlink()
            template = self._get_related_email_template(self.key_type, 'cancelled')
            self.env['mail.template'].browse(template.id).sudo().send_mail(self.id)
            obj_facilities = self.env['isy.ticketing.requests'].search([('parent_id', '=', self.id)])
            for obj_fac in obj_facilities:
                obj_fac.write({'cancellation_reason': self.cancellation_reason})
                obj_fac.cancel_process()
            obj_technologies = self.env['isy.technology.request'].search([('parent_id', '=', self.id)])
            for obj_tech in obj_technologies:
                obj_tech.request_cancelled()

    @api.constrains('date_from', 'date_to')
    def onchange_date_to(self):
        for each in self:
            if each.date_from > each.date_to:
                raise UserError('Date To must be greater than Date From')

    @api.onchange('schedule_start_date', 'start_time')
    def onchange_schedule_from_datetime(self):
        if self.key_type == 'transportation' and self.schedule_start_date and self.start_time:
            if self.start_time:
                try:
                    start_time = float(self.start_time)  # Ensure it's a float
                    hours = int(start_time)  # Extract the hour part
                    minutes = int((start_time - hours) * 60)  # Convert the decimal part to minutes
                    start_time_str = '{:02}:{:02}'.format(hours, minutes)
                except ValueError:
                    start_time_str = "00:00"  # Default value in case of invalid format
            else:
                start_time_str = "00:00"  # Default value in case of invalid format

            date_from = datetime.strptime(f"{self.schedule_start_date} {start_time_str}:00", "%Y-%m-%d %H:%M:%S")
            self.date_from = date_from - timedelta(hours=6, minutes=30)

    @api.onchange('schedule_end_date', 'end_time')
    def onchange_schedule_to_datetime(self):
        if self.key_type == 'transportation' and self.schedule_end_date and self.end_time:
            if self.end_time:
                try:
                    end_time = float(self.end_time)  # Ensure it's a float
                    hours = int(end_time)  # Extract the hour part
                    minutes = int((end_time - hours) * 60)  # Convert the decimal part to minutes
                    end_time_str = '{:02}:{:02}'.format(hours, minutes)
                except ValueError:
                    end_time_str = "00:00"  # Default value in case of invalid format
            else:
                end_time_str = "00:00"  # Default value in case of invalid format

            date_to = datetime.strptime(f"{self.schedule_end_date} {end_time_str}:00", "%Y-%m-%d %H:%M:%S")
            self.date_to = date_to - timedelta(hours=6, minutes=30)

    @api.onchange('date_from', 'date_to')
    def check_availability(self):
        if self.date_from and self.date_to and self.no_of_passengers:
            self.fleet = ''
            fleet_obj = self.env['fleet.vehicle'].search([])
            for i in fleet_obj:
                for each in i.reserved_time:
                    if each.date_from <= self.date_from <= each.date_to:
                        i.write({'check_availability': False})
                    elif self.date_from < each.date_from:
                        if each.date_from <= self.date_to <= each.date_to:
                            i.write({'check_availability': False})
                        elif self.date_to > each.date_to:
                            i.write({'check_availability': False})
                        else:
                            i.write({'check_availability': True})
                    else:
                        i.write({'check_availability': True})

    def fleet_reserved(self,reserved=False):
        fleet_obj = self.fleet
        check_availability = 0
        for each in fleet_obj.reserved_time.filtered(lambda x: x.id!=self.reserved_fleet_id.id):
            if not (self.date_from>=each.date_to or self.date_to<=each.date_from):
                check_availability = 1
                user = each.user.name
                e_df = each.date_from+timedelta(hours=6,minutes=30)
                e_dt = each.date_to+timedelta(hours=6,minutes=30)
                break
        
        if check_availability == 0:
            if reserved==True:
                self.reserved_fleet_id.sudo().write({
                                            'date_from': self.date_from,
                                            'date_to': self.date_to,
                                            })
            else:
                if fleet_obj and not fleet_obj.reserved_time.filtered(lambda x: x.id==self.reserved_fleet_id.id):
                    reserved_id = fleet_obj.reserved_time.create({'user': self.create_uid.id,
                                                                   'date_from': self.date_from,
                                                                   'date_to': self.date_to,
                                                                   'reserved_obj': fleet_obj.id,
                                                                   })
                    self.write({'reserved_fleet_id': reserved_id.id})
        else:
            raise UserError('Sorry This vehicle is already requested by %s from %s to %s.'%(user,e_df,e_dt))



    def driver_reserved(self):
        driver_obj = self.driver_id
        check_availability = 0
        for each in driver_obj.reserved_time.filtered(lambda x: x.ticket_id.id!=self.id):
            if not (self.date_from>=each.date_to or self.date_to<=each.date_from):
                check_availability = 1
                t_name = each.ticket_id.name
                e_df = each.date_from+timedelta(hours=6,minutes=30)
                e_dt = each.date_to+timedelta(hours=6,minutes=30)
                break
        if check_availability == 0:
            reserved_obj = driver_obj.reserved_time.filtered(lambda x: x.ticket_id.id==self.id)
            reserved_obj.sudo().write({
                    'date_from': self.date_from,
                    'date_to': self.date_to,
                })
        else:
            raise UserError('Sorry This driver is already assigned from %s to %s for %s.'%(e_df,e_dt,t_name))

        template = self._get_related_email_template(self.key_type, 'assign')
        self.env['mail.template'].browse(template.id).sudo().send_mail(self.id)

        template = self._get_related_email_template(self.key_type, 'assign_info')
        self.env['mail.template'].browse(template.id).sudo().send_mail(self.id)
