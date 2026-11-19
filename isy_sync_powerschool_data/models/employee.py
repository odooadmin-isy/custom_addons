# -*- coding: utf-8 -*-

import json
import logging

import requests

from odoo import api, fields, models

from .powerschool_api import get_powerschool_headers

_logger = logging.getLogger(__name__)


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    dcid = fields.Integer(string='DCID')
    x_staff_address = fields.Char(string='Staff Address')
    x_hire_date = fields.Char(string='Joining Date')
    x_gender = fields.Char(string='Gender')
    x_enthnicity = fields.Char(string='Ethnicity')
    x_department = fields.Char(string='Department')
    x_job = fields.Char(string='Job Title')
    x_nrc_passport = fields.Char(string='NRC Or Passport')
    x_last_date = fields.Char(string='Last Date')

    @api.model
    def sync_employee_data(self):
        try:
            hed = get_powerschool_headers()
            myresponse = requests.post(
                'https://powerschool.isyedu.org/ws/schema/query/api.school.pull_odoo_staff?pagesize=0',
                headers=hed,
            )
            mydata = myresponse.json()
            mydata = mydata and mydata['record'] or []
            dcid_list = []
            for value in mydata:
                dcid_list.append(int(value.get('dcid')))
                employee = self.env['hr.employee'].with_context(active_test=False).search(
                    [('dcid', '=', int(value.get('dcid')))],
                    limit=1,
                )
                vals = {
                    'dcid': value.get('dcid'),
                    'name': '%s %s' % (value.get('first_name'), value.get('last_name')),
                    'x_staff_address': value.get('staff_address'),
                    'x_hire_date': value.get('hire_date'),
                    'x_gender': value.get('gender'),
                    'x_enthnicity': value.get('ethnicity'),
                    'x_department': value.get('department'),
                    'x_job': value.get('job_title'),
                    'x_nrc_passport': value.get('passport_nrc'),
                    'x_last_date': value.get('last_date'),
                    'work_email': value.get('email_address'),
                    'barcode': value.get('staff_id'),
                }
                if employee and employee.dcid == int(value.get('dcid')):
                    vals['active'] = True
                    employee.sudo().write(vals)
                    if employee.sudo().user_id and not employee.sudo().user_id.active:
                        employee.sudo().user_id.write({'active': True})
                else:
                    employee = self.sudo().create(vals)

                if employee.sudo().work_contact_id and not employee.sudo().work_contact_id.x_studio_is_a_employee_1:
                    employee.sudo().work_contact_id.write({'x_studio_is_a_employee_1': True})
            inactive_emp = self.env['hr.employee'].search([('dcid', 'not in', dcid_list)])
            inactive_emp.mapped('user_id').write({'active': False})
            inactive_emp.write({'active': False})
        except requests.HTTPError as e:
            _logger.debug(
                'Data request failed with code: %r, msg: %r, content: %r',
                e.response.status_code, e.response.reason, e.response.content,
            )
            raise
        return True

    def sync_employee_request(self):
        for employee in self:
            if not employee.dcid:
                continue
            try:
                hed = get_powerschool_headers()
                myparams = {'dcid': employee.dcid}
                myresponse = requests.post(
                    'https://powerschool.isyedu.org/ws/schema/query/api.school.pull_single_odoo_staff',
                    data=json.dumps(myparams),
                    headers=hed,
                )
                mydata = myresponse.json()
                if mydata and mydata['record']:
                    values = mydata['record'][0]
                    employee.sudo().write({
                        'dcid': values.get('dcid'),
                        'name': '%s %s' % (values.get('first_name'), values.get('last_name')),
                        'x_staff_address': values.get('staff_address'),
                        'x_hire_date': values.get('hire_date'),
                        'x_gender': values.get('gender'),
                        'x_enthnicity': values.get('ethnicity'),
                        'x_department': values.get('department'),
                        'x_job': values.get('job_title'),
                        'x_nrc_passport': values.get('passport_nrc'),
                        'x_last_date': values.get('last_date'),
                        'work_email': values.get('email_address'),
                        'barcode': values.get('staff_id'),
                    })
                    if employee.sudo().work_contact_id and not employee.sudo().work_contact_id.x_studio_is_a_employee_1:
                        employee.sudo().work_contact_id.write({'x_studio_is_a_employee_1': True})
            except requests.HTTPError as e:
                _logger.debug(
                    'Data request failed with code: %r, msg: %r, content: %r',
                    e.response.status_code, e.response.reason, e.response.content,
                )
                raise
        return True
