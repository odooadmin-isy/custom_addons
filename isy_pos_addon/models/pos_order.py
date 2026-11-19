# -*- coding: utf-8 -*-

from odoo import models, api, _
from odoo.exceptions import UserError


class PosOrder(models.Model):
    _inherit = 'pos.order'

    @api.model_create_multi
    def create(self, vals_list):
        # POS sync creates paid orders in one create(). Automation on "Paid"
        # runs as soon as create() returns, so the card must be deducted here
        # or the mail still shows the old partner.card_balance.
        orders = super().create(vals_list)
        orders.filtered(lambda o: o.state == 'paid')._isy_process_card_payments()
        return orders

    def action_pos_order_paid(self):
        self._isy_process_card_payments()
        return super().action_pos_order_paid()

    def _isy_process_card_payments(self):
        Usage = self.env['isy.card.usage.history'].sudo()
        for order in self:
            card_payments = order.payment_ids.filtered(lambda p: p.payment_method_id.use_card)
            if not card_payments:
                continue
            if Usage.search_count([('order_ref', '=', order.pos_reference)]):
                continue
            partner = order.partner_id
            if not partner:
                raise UserError(_("A customer is required for card payment."))
            for payment in card_payments:
                amount = payment.amount
                available = partner.card_balance
                if available < amount:
                    raise UserError(_(
                        "Insufficient card balance for customer %s. Required: %s, Available: %s",
                        partner.name, amount, available,
                    ))
                partner.sudo().write({'card_balance': available - amount})
                partner.flush_recordset(['card_balance'])
                Usage.create({
                    'partner_id': partner.id,
                    'pos_config_id': order.session_id.config_id.id,
                    'amount': amount,
                    'barcode': partner.card_barcode,
                    'student_number': partner.student_number if 'student_number' in partner._fields else False,
                    'ptype': 'POS',
                    'order_ref': order.pos_reference,
                })


class PosOrderLine(models.Model):
    _inherit = 'pos.order.line'
    _order = 'id desc'


class PosOrderLineActionHelper(models.AbstractModel):
    _name = 'pos.order.line.action.helper'
    _description = 'POS Order Line Action Helper'

    @api.model
    def get_my_pos_order_lines(self):
        user = self.env.user
        allowed_pos = user.allowed_pos
        domain = [
            ('order_id.session_id.config_id', 'in', allowed_pos.ids)
        ]
        return {
            'type': 'ir.actions.act_window',
            'name': 'Order lines',
            'res_model': 'pos.order.line',
            'view_mode': 'list',
            'domain': domain,
        }
