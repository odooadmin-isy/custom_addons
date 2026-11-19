# -*- coding: utf-8 -*-

from datetime import date

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    sequence_generated = fields.Boolean(string='Sequence Generated', copy=False)

    def _get_journal_ir_sequence(self):
        self.ensure_one()
        journal = self.journal_id
        if (
            journal.refund_sequence
            and journal.refund_sequence_id
            and self.move_type in ('out_refund', 'in_refund')
        ):
            return journal.refund_sequence_id
        return journal.sequence_id

    def _must_check_constrains_date_sequence(self):
        if self.journal_id.sequence_id:
            return False
        return super()._must_check_constrains_date_sequence()

    @api.depends('posted_before', 'state', 'journal_id', 'date', 'move_type', 'origin_payment_id')
    def _compute_name(self):
        custom = self.filtered(lambda move: move.journal_id.sequence_id)
        standard = self - custom
        if standard:
            super(AccountMove, standard)._compute_name()
        for move in custom.sorted(lambda move: (move.date or date.max, move.ref or '', move._origin.id or 0)):
            if move.state == 'cancel':
                continue
            has_name = bool(move.name and move.name != '/')
            if has_name or move.sequence_generated:
                continue
            if move.state == 'draft':
                move.name = '/'
                continue
            if not move.date:
                continue
            sequence = move._get_journal_ir_sequence()
            if not sequence:
                raise UserError(_('Please define a sequence on your journal.'))
            sequence_date = move.invoice_date or move.date
            move.name = sequence.with_context(
                ir_sequence_date=sequence_date,
                bypass_constrains=True,
            ).next_by_id(sequence_date=sequence_date)
            move.sequence_generated = True
        if custom:
            custom._inverse_name()
