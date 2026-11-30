# -*- coding: utf-8 -*-
from calendar import monthrange
import logging

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class HrPayslipApprovalGeneration(models.TransientModel):
    _name = 'hr.payslip.approval.generation'
    _description = 'Payslip Approval Generation'

    def _get_default_employee(self):
        obj_employee = self.env['hr.employee'].search([('user_id','=',self.env.user.id)])
        return obj_employee.id

    name = fields.Many2one('hr.employee',string="Request By", default=_get_default_employee)
    date_from = fields.Date(string="Request Date From")
    date_to = fields.Date(string="Request Date To")

    @api.onchange('date_from')
    def _onchange_date_from(self):
        if self.date_from:
            date_from = self.date_from
            last_day_of_month = date_from.replace(
                day=monthrange(date_from.year, date_from.month)[1])
            self.date_to = last_day_of_month
        else:
            self.date_to = False
        
    def generate_approval_request(self):
        _logger.info(
            "========================= Starting Payslip Approval Request ===================")
        given_date_from = self.date_from
        first_day_of_month = given_date_from.replace(day=1)
        if str(given_date_from) != str(first_day_of_month):
            raise ValidationError(_("Request date from must be first date of the month!"))
        given_date_to = self.date_to
        last_day_of_month = given_date_to.replace(
            day=monthrange(given_date_to.year, given_date_to.month)[1])
        
        if str(given_date_to) != str(last_day_of_month):
            raise ValidationError(_("Request date to must be last date of the month!"))

        if given_date_from.year != given_date_to.year or given_date_from.month != given_date_to.month:
            raise ValidationError(_("Request date from and request date to must be the same year and month!"))

        vals = {}
        val_details = []
        obj_hr_payslip_approval = self.env['hr.payslip.approval']

        obj_existing_records = obj_hr_payslip_approval.search([('date_from','=', self.date_from),('date_to','=', self.date_to), ('state','!=', 'cancelled')])
        if obj_existing_records:
            raise ValidationError(_("Already requested payslip approval for this date duration."))

        #1. Get first approval and second approval from ir.config.parameters
        #2. Get date from/to, request employee
        #3. Get active employees from contract
        #4. Validation
        #5. Create hr payslip approval and its details.
        first_approval_id = self.env['ir.config_parameter'].sudo().get_param(
            'mt_isy.hrpayslipapproval_first_approval_employee', 0)
        obj_first_approval_employee = self.env['hr.employee'].search(
            [('id', '=', first_approval_id)]).id or False

        second_approval_id = self.env['ir.config_parameter'].sudo().get_param(
            'mt_isy.hrpayslipapproval_second_approval_employee', 0)
        obj_second_approval_employee = self.env['hr.employee'].search(
            [('id', '=', second_approval_id)]) or False

        date_from = self.date_from
        date_to = self.date_to
        request_employee_id = self.name.id
        #===================== Done for hrpayslipapproval header information=====================
        obj_contracts = self.env['hr.version'].sudo().search([('contract_status', '=', 'running')]).sudo()
        for obj_contract in obj_contracts:
            # if obj_contract.employee_id.name == 'Sandra Lee Sheppard':
            #     import pdb; pdb.set_trace()

            employee_type = 'local' if 'Local' in [
                x.name for x in obj_contract.employee_id.category_ids] else 'expatriate'
            if employee_type == 'local':
                annual_retirement = obj_contract.x_studio_local_annual_retirement_1
                monthly_retirement = obj_contract.x_studio_local_monthly_retirement_1
                contract_type = 'local100'
            else:
                annual_retirement = obj_contract.x_studio_expatriate_annual_retirement
                monthly_retirement = obj_contract.x_studio_expatriate_monthly_retirement
                if obj_contract.sudo().company_id.short_name == 'GTY':
                    contract_type = 'expat40'
                else:# ISYA
                    contract_type = 'expat60'
            extra_duty_percent = obj_contract.extra_duty_allw
            val_details.append((0, 0, {
                'name': obj_contract.employee_id.id,
                'employee_type': employee_type,
                'job_title': obj_contract.x_studio_job_title_1,
                'wage': obj_contract.wage,
                'monthly_salary': obj_contract.x_studio_monthly_salary,
                'annual_retirement': annual_retirement if not obj_contract.unpaid_retirement else 0,
                'monthly_retirement': monthly_retirement if not obj_contract.unpaid_retirement else 0,
                'extra_duty_percent': extra_duty_percent,
                'contract_type':contract_type
            }))
        vals.update(
            {
                'date_from': date_from,
                'date_to': date_to,
                'request_employee_id': request_employee_id,
                'first_approval': first_approval_id,
                'second_approval': second_approval_id,
                'hr_payslip_approval_details': val_details,
            }
        )
        obj_hr_payslip_approval.create(vals)
        _logger.info("========================= End Payslip Approval Request ===================")
        return True
