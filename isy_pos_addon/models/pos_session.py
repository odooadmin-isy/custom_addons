# -*- coding: utf-8 -*-

from collections import defaultdict

from odoo.exceptions import UserError
from odoo.tools import float_is_zero

from odoo import fields, models, _


class PosSession(models.Model):
    _inherit = 'pos.session'

    commission_move_id = fields.Many2one('account.move', string='Commission Entry', readonly=True, copy=False)
    card_sale_payment_move_id = fields.Many2one('account.move', string='Card Sale Payment Entry', readonly=True, copy=False)

    def _validate_session(self, balancing_account=False, amount_to_balance=0, bank_payment_method_diffs=None):
        result = super()._validate_session(balancing_account, amount_to_balance, bank_payment_method_diffs)
        if result is True:
            self._create_commission_account_move()
            self._create_card_sale_payment_account_move()
        return result

    def _get_vendor_payment_default_account(self, payment_method):
        return payment_method.with_company(self.company_id).journal_id.default_account_id

    def _get_payment_totals_by_account(self):
        """Aggregate closed-order payment amounts by payment method account.

        Returns dict of account -> {'amount': session currency, 'amount_converted': company currency}.
        """
        self.ensure_one()
        amounts = lambda: {'amount': 0.0, 'amount_converted': 0.0}
        account_totals = defaultdict(amounts)
        for payment_method in self.payment_method_ids:
            payment_account = self._get_vendor_payment_default_account(payment_method)
            for order in self._get_closed_orders():
                for payment in order.payment_ids:
                    if payment.payment_method_id != payment_method:
                        continue
                    if float_is_zero(payment.amount, precision_rounding=self.currency_id.rounding):
                        continue
                    account_totals[payment_account] = self._update_amounts(
                        account_totals[payment_account],
                        {'amount': payment.amount},
                        payment.payment_date,
                    )
        return {
            account: totals
            for account, totals in account_totals.items()
            if not float_is_zero(totals['amount'], precision_rounding=self.currency_id.rounding)
        }

    def _prepare_journal_line_vals(self, name, account, amount, amount_converted, credit=True, partner=False):
        """Build move line vals with currency conversion support."""
        partial_vals = {
            'name': name,
            'account_id': account.id,
        }
        if partner:
            partial_vals['partner_id'] = partner.id
        if credit:
            return self._credit_amounts(partial_vals, amount, amount_converted)
        return self._debit_amounts(partial_vals, amount, amount_converted)

    def _create_card_sale_payment_account_move(self):
        self.ensure_one()
        if self.card_sale_payment_move_id:
            return self.card_sale_payment_move_id

        config = self.config_id
        if not config.is_vendor_payment:
            return self.env['account.move']

        pos_payment_account = config.pos_payment_account_id
        vendor_control_account = config.vendor_control_account_id
        if not pos_payment_account or not vendor_control_account:
            raise UserError(_(
                'Please configure POS Payment Account and Vendor Control Account on POS config "%s".',
                config.display_name,
            ))

        account_totals = self._get_payment_totals_by_account()
        date = fields.Date.context_today(self)
        is_card_sale_payment = False
        line_vals = []
        payment_method = self.env['pos.payment.method']
        for payment_method in self.payment_method_ids:
            if payment_method.use_card:
                default_account_id = payment_method.journal_id.default_account_id
                if default_account_id not in account_totals:
                    break

                is_card_sale_payment = True
                card_sale_payment_amount = account_totals[default_account_id]['amount']
                card_sale_payment_amount_converted = self._amount_converter(card_sale_payment_amount, date, True)

                line_vals = []
                line_vals.append((0, 0, self._prepare_journal_line_vals(
                    _('Card Sale Payment - %s', self.name),
                    vendor_control_account,
                    card_sale_payment_amount,
                    card_sale_payment_amount_converted,
                    credit=True,
                )))
                line_vals.append((0, 0, self._prepare_journal_line_vals(
                    _('Card Sale Payment - %s', self.name),
                    pos_payment_account,
                    card_sale_payment_amount,
                    card_sale_payment_amount_converted,
                    credit=False,
                )))

        if is_card_sale_payment:
            move = self.env['account.move'].sudo().with_company(self.company_id).create({
                'journal_id': payment_method.journal_id.id,
                'date': date,
                'ref': _('Card Sale Payment %s', self.name),
                'line_ids': line_vals,
            })
            move.action_post()
            self.card_sale_payment_move_id = move.id
            return move

        return self.env['account.move']

    def _create_commission_account_move(self):
        self.ensure_one()
        if self.commission_move_id:
            return self.commission_move_id

        config = self.config_id
        if not config.is_vendor_payment:
            return self.env['account.move']

        commission_percentage = config.commission_percentage
        commission_journal = config.commission_journal_id
        adjustment_account = config.adjustment_account_id
        vendor_control_account = config.vendor_control_account_id
        vendor = config.vendor_id

        if not commission_percentage:
            return self.env['account.move']
        if not commission_journal or not commission_journal.default_account_id or\
                not adjustment_account or not vendor_control_account or not vendor:
            raise UserError(_(
                'Please configure Commission Journal (with default account), Adjustment Account, Vendor Control Account, and Vendor on POS config "%s".',
                config.display_name,
            ))

        account_totals = self._get_payment_totals_by_account()
        if not account_totals:
            return self.env['account.move']

        date = fields.Date.context_today(self)
        line_vals = []
        total_commission_amount = 0.0
        total_commission_amount_converted = 0.0

        for payment_account, totals in account_totals.items():
            total_amount = totals['amount']
            total_amount_converted = totals['amount_converted']
            commission_amount = self.currency_id.round(total_amount * commission_percentage / 100.0)
            commission_amount_converted = self._amount_converter(commission_amount, date, True)

            total_commission_amount += commission_amount
            total_commission_amount_converted += commission_amount_converted

            line_vals.append((0, 0, self._prepare_journal_line_vals(
                _('POS Payment %s - %s', payment_account.display_name, self.name),
                payment_account,
                total_amount,
                total_amount_converted,
                credit=True,
            )))
            line_vals.append((0, 0, self._prepare_journal_line_vals(
                _('POS Payment - %s', self.name),
                vendor_control_account,
                total_amount,
                total_amount_converted,
                credit=False,
                partner=vendor,
            )))

        if not float_is_zero(total_commission_amount, precision_rounding=self.currency_id.rounding):
            line_vals.append((0, 0, self._prepare_journal_line_vals(
                _('%s Commission - %s percent', vendor.name, commission_percentage),
                commission_journal.default_account_id,
                total_commission_amount,
                total_commission_amount_converted,
                credit=True,
                partner=vendor,
            )))
            line_vals.append((0, 0, self._prepare_journal_line_vals(
                _('POS Payment Commission for %s', vendor.name),
                vendor_control_account,
                total_commission_amount,
                total_commission_amount_converted,
                credit=False,
                partner=vendor,
            )))

        move = self.env['account.move'].sudo().with_company(self.company_id).create({
            'journal_id': commission_journal.id,
            'date': date,
            'ref': _('Commission %s', self.name),
            'line_ids': line_vals,
        })
        move.action_post()
        self.commission_move_id = move.id
        return move

    def _get_sale_key(self, base_line):
        key = super()._get_sale_key(base_line)
        record = base_line.get('record')
        key['customer_note'] = (record.customer_note or '') if record else ''
        partner = record.order_id.partner_id if record else False
        key['partner_id'] = partner.id if partner else False
        return key

    def _get_sale_vals(self, key, sale_vals):
        vals = super()._get_sale_vals(key, sale_vals)
        customer_note = key.get('customer_note') or ''
        if customer_note:
            vals['name'] = '%s [%s]' % (vals['name'], customer_note)
        partner_id = key.get('partner_id')
        if not partner_id and self.config_id.is_vendor_payment:
            partner_id = self.config_id.vendor_id.id
        if partner_id:
            vals['partner_id'] = partner_id
        return vals

    def _get_split_account_payment_vals(self, payment, amounts, accounting_partner, destination_account):
        vals = super()._get_split_account_payment_vals(payment, amounts, accounting_partner, destination_account)
        if not payment.payment_method_id.outstanding_account_id:
            chart_template = self.with_context(
                allowed_company_ids=self.company_id.root_id.ids
            ).env['account.chart.template']
            outstanding = (
                chart_template.ref('account_journal_payment_debit_account_id', raise_if_not_found=False)
                or self.company_id.transfer_account_id
            )
            if outstanding:
                vals['force_outstanding_account_id'] = outstanding.id
        return vals

    def _get_balancing_account(self):
        result = super()._get_balancing_account()
        if self.config_id.is_vendor_payment:
            return self.config_id.adjustment_account_id
        return result
