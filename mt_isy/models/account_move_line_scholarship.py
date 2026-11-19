# -*- coding: utf-8 -*-
import io
import base64
from datetime import date

from odoo import models

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None

import logging
_logger = logging.getLogger(__name__)


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    """
    @api.model_create_multi
    def create(self, vals_list):
        # OVERRIDE
        ACCOUNTING_FIELDS = ('debit', 'credit', 'amount_currency')
        BUSINESS_FIELDS = ('price_unit', 'quantity', 'discount', 'tax_ids')
        # check amount_currency
        for vals in vals_list:
            move = self.env['account.move'].browse(vals['move_id'])
            vals.setdefault('company_currency_id', move.company_id.currency_id.id) # important to bypass the ORM limitation where monetary fields are not rounded; more info in the commit message

            if move.is_invoice(include_receipts=True):
                currency = move.currency_id
                partner = self.env['res.partner'].browse(vals.get('partner_id'))
                taxes = self.resolve_2many_commands('tax_ids', vals.get('tax_ids', []), fields=['id'])
                tax_ids = set(tax['id'] for tax in taxes)
                taxes = self.env['account.tax'].browse(tax_ids)

                # Ensure consistency between accounting & business fields.
                # As we can't express such synchronization as computed fields without cycling, we need to do it both
                # in onchange and in create/write. So, if something changed in accounting [resp. business] fields,
                # business [resp. accounting] fields are recomputed.
                if any(vals.get(field) for field in ACCOUNTING_FIELDS):
                    if vals.get('currency_id'):
                        balance = vals.get('amount_currency', 0.0)
                    else:
                        balance = vals.get('debit', 0.0) - vals.get('credit', 0.0)
                    price_subtotal = self._get_price_total_and_subtotal_model(
                        vals.get('price_unit', 0.0),
                        vals.get('quantity', 0.0),
                        vals.get('discount', 0.0),
                        currency,
                        self.env['product.product'].browse(vals.get('product_id')),
                        partner,
                        taxes,
                        move.type,
                    ).get('price_subtotal', 0.0)
                    vals.update(self._get_fields_onchange_balance_model(
                        vals.get('quantity', 0.0),
                        vals.get('discount', 0.0),
                        balance,
                        move.type,
                        currency,
                        taxes,
                        price_subtotal
                    ))
                    vals.update(self._get_price_total_and_subtotal_model(
                        vals.get('price_unit', 0.0),
                        vals.get('quantity', 0.0),
                        vals.get('discount', 0.0),
                        currency,
                        self.env['product.product'].browse(vals.get('product_id')),
                        partner,
                        taxes,
                        move.type,
                    ))
                elif any(vals.get(field) for field in BUSINESS_FIELDS):
                    vals.update(self._get_price_total_and_subtotal_model(
                        vals.get('price_unit', 0.0),
                        vals.get('quantity', 0.0),
                        vals.get('discount', 0.0),
                        currency,
                        self.env['product.product'].browse(vals.get('product_id')),
                        partner,
                        taxes,
                        move.type,
                    ))
                    vals.update(self._get_fields_onchange_subtotal_model(
                        vals['price_subtotal'],
                        move.type,
                        currency,
                        move.company_id,
                        move.date,
                    ))

        lines = super(AccountMoveLine, self).create(vals_list)

        moves = lines.mapped('move_id')
        if self._context.get('check_move_validity', True):
            moves._check_balanced()
        moves._check_fiscalyear_lock_date()
        lines._check_tax_lock_date()

        return lines
    """

    def get_balance(self):
        account_ids = self.env['account.account'].search(['&','|','&',('account_type','=',9), ('x_community_deposit','=',True),('code','=','251015'),('company_id','=',4)])
        aml_datas = self.search_read([
            ('account_id','in',account_ids.ids),
            ('move_id.state','=','posted'),
            ('date','<=',date.today())
            ],['account_id','debit','credit'])
        
        fp = io.BytesIO()
        workbook = xlsxwriter.Workbook(fp, {})
        worksheet = workbook.add_worksheet('Community Deposit Balance')

        header = workbook.add_format({'font_size': 10, 'border': 1, 'align': 'center', 'bold':True,
                                      'valign': 'vcenter', 'bg_color': 'silver'})
        format_cell_qty = workbook.add_format({'font_size': 10, 'border': 1, 'align': 'right','num_format':'_(* #,##0.00_);_(* \(#,##0.00\);_(* "-"??_);_(@_)', 'bold': True, 'font_color':'#666666' })
        format_cell = workbook.add_format({'font_size': 10, 'border': 1, 'align': 'left','indent':1, 'bold':True, 'font_color':'#666666' })

        row = 0
        col = 0
        worksheet.write(row,col,'Account Name',header)
        worksheet.set_column(col,col,40)
        col += 1
        worksheet.write(row,col,'Debit',header)
        worksheet.set_column(col,col+2,15)
        col += 1
        worksheet.write(row,col,'Credit',header)
        col += 1
        worksheet.write(row,col,'Balance',header)
        
        row += 1
        for acc_id in account_ids:
            res = list(filter(lambda x: x.get('account_id')[0]==acc_id.id,aml_datas))
            debit = sum([x.get('debit') for x in res])
            credit = sum([x.get('credit') for x in res])
            balance = debit-credit
            col = 0
            worksheet.write(row,col,acc_id.display_name,format_cell)
            col += 1
            worksheet.write(row,col,debit,format_cell_qty)
            col += 1
            worksheet.write(row,col,credit,format_cell_qty)
            col += 1
            worksheet.write(row,col,balance,format_cell_qty)
            col += 1
            row += 1
        workbook.close()
        fp.seek(0)
        file = base64.b64encode(fp.read())
        fp.close()

        current_str = str(date.today())
        data_id = self.env['ir.attachment'].create({
                        'name': "Community Deposit Balance on " + current_str + ".xlsx",
                        'type': 'binary',
                        'datas': file,
                        'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    })
        return [(6,0, [data_id.id])]


    def _cron_sending_scholarship_fund_noti(self):
        _logger.debug('###### Ohnmar # Sending email for Schedular Fund.')
        template = self.env.ref('mt_isy.scholarship_acc_for_eom_mail_template')
        template.attachment_ids = self.get_balance()
        self.env['mail.template'].browse(template.id).send_mail(self.search([],limit=1).id)
