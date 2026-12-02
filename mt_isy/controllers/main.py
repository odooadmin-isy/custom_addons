# -*- coding: utf-8 -*-
import json
import jwt
import logging
_logger = logging.getLogger(__name__)

from odoo import http
from odoo.http import request, Response
from odoo.addons.web.controllers.session import Session
from odoo.addons.web.controllers.report import ReportController
from odoo.addons.account.controllers.portal import PortalAccount
from odoo.exceptions import AccessError, MissingError

class AccountInvoiceController(http.Controller):

    @http.route('/invoices', methods=['POST'], csrf=False, type='http', auth="none")
    def print_id(self, **kw):

        encoded_jwt = request.httprequest.headers.get('Api-Key') or False
        credential_dict = jwt.decode(encoded_jwt, '3498CA36F63D31C8C5311BB657C8B', algorithms=['HS256'])

        username = credential_dict['username']
        password = credential_dict['password']
        database = request.env['ir.config_parameter'].sudo().get_param('database.db_name') or False
        if database == False:
            status = {'code': 401, 'description': "Unauthorized. Please contact to system administrator to define default database."}
            return json.dumps(status)
        result = Session.authenticate(self, database, username, password)
        if not result.get('uid'):
            status = {'code': 401, 'description': "Unauthorized Api Token."}
            return json.dumps(status)

        student_id = kw['student_id']
        enc_student_id_dict = jwt.decode(kw['enc_student_id'], '3498CA36F63D31C8C5311BB657C8B', algorithms=['HS256'])
        enc_student_id = enc_student_id_dict['enc_student_id']
        if int(student_id) == int(enc_student_id):
            partner_student_id = request.env['res.partner'].search([('student_number', '=', student_id)])
            if not partner_student_id:
                status = {'code': 404, 'description': "Not Found. Student does not exist in Odoo."}
                return json.dumps(status)
            last_invoice_id = request.env['account.move'].search([('partner_id', '=', partner_student_id.id),('move_type','=','out_invoice')], limit=1, order='id desc')
            if not last_invoice_id:
                status = {'code': 404, 'description': "Not Found. There has no invoice for this student."}
                return json.dumps(status)
            data = '["/report/pdf/account_report_customization.report_invoice_student/%s","qweb-pdf"]' % (last_invoice_id.id,)

            response = ReportController.report_download(ReportController(), data)
            return response
        else:
            status = {'code': 404, 'description': "Not Found. Unauthorized student id."}
            return json.dumps(status)

class CustomerPortalISY(PortalAccount):

    @http.route(['/my/journalentry/<int:invoice_id>'], type='http', auth="public", website=True)
    def portal_my_journalentry_detail(self, invoice_id, access_token=None, report_type=None, download=False, **kw):
        try:
            invoice_sudo = self._document_check_access('account.move', invoice_id, access_token)
        except (AccessError, MissingError):
            return request.redirect('/my')
        if report_type in ('html', 'pdf', 'text'):
            return self._show_report(model=invoice_sudo, report_type=report_type, report_ref='mt_isy.report_account_move_amn_custom', download=download)

        values = self._invoice_get_page_view_values(invoice_sudo, access_token, **kw)
        return request.render("account.portal_invoice_page", values)
