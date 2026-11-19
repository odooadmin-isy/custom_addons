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

    # @http.route("/check_method_get", auth='none', type='http',method=['GET'])
    # def check_method_get(self,**values):
    #     headers = {'Content-Type': 'application/json'}
    #     body = { 'results': { 'code':200, 'message':'OK' } }

    #     return Response(json.dumps(body), headers=headers)

    # 1. Define allow_domain_ps
    # 2. Define ps_api_decode_secret
    # 3. Define ps_student_decode_secret
    # 4. Define database.db_name
    @http.route('/invoices', methods=['POST'], csrf=False, type='http', auth="none")
    def print_id(self, **kw):
        #check allow url or not
        # allow_url = request.env['ir.config_parameter'].sudo().get_param('allow_domain_ps') or False
        # _logger.info(request.httprequest.environ)
        # if request.httprequest.environ.get('REMOTE_ADDR') != allow_url:
        #     if allow_url == False:
        #         status = {'code': 401, 'description': "Unauthorized. Please contact to system administrator to define allow url."}
        #     else:
        #         status = {'code': 401, 'description': "Unauthorized. Request URL is not allowed."}
        #     return json.dumps(status)
        #get api token and decryption by using HS256 JWT auth

        #b'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJ1c2VybmFtZSI6Im9kb29hZG1pbkBpc3llZHUub3JnIiwicGFzc3dvcmQiOiJPZDAwQGRtIW4yMDIwIn0.drO_eJxRdVMwuZDc7irNHzLOIGfsEGET1cYE6pL1bT0'
        # 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VybmFtZSI6Im9kb29hZG1pbkBpc3llZHUub3JnIiwicGFzc3dvcmQiOiIyMDIyT2QwMEBkbSFuIn0.YN6dssWrVCSZMzi4Ytw0tRdzXMIyJUSGpbuIyne8eDg'
        #get encrypted api-key

        encoded_jwt = request.httprequest.headers.get('Api-Key') or False
    
        #encoded_jwt = request.httprequest.headers.get('Api-Key') or False
        #decode username and password dict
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

        # jwt.encode({"enc_student_id": "106365"}, "3498CA36F63D31C8C5311BB657C8B", algorithm="HS256")
        # {"student_id":"106365",'enc_student_id':'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJlbmNfc3R1ZGVudF9pZCI6IjEwNjM2NSJ9.P9Dc5iYufHK9mxuWpCsDsXE660-FTL8amruxkUZ8rKo'}
        student_id = kw['student_id']
        #matching actual student_id and encrypted student id 105957
        #eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJlbmNfc3R1ZGVudF9pZCI6MTA1OTU3fQ.fWudP2jy2HvMeUDLgCM-gpzPwEsHN2vjAfQ-Etr7B9I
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
            data = '["/report/pdf/account.report_invoice_with_payments_23_24/%s","qweb-pdf"]' % (last_invoice_id.id,)
            #response = main.ReportController.report_download(main.ReportController(), data, request.session.session_token)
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
