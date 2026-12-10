# -*- coding: utf-8 -*-
import json

from odoo import models
from odoo.tools import html2plaintext


class AccountGeneralLedgerReportHandler(models.AbstractModel):
    _inherit = 'account.general.ledger.report.handler'

    def _report_custom_engine_general_ledger(self, expressions, options, date_scope, current_groupby, next_groupby, offset=0, limit=None, warnings=None):
        result = super()._report_custom_engine_general_ledger(
            expressions, options, date_scope, current_groupby, next_groupby,
            offset=offset, limit=limit, warnings=warnings,
        )
        if not current_groupby:
            result['note'] = None
            return result

        notes_by_line = {}
        if current_groupby == 'id_with_accumulated_balance':
            line_ids = []
            for key, _entry in result:
                line_id = self._isy_gl_line_id(key)
                if line_id:
                    line_ids.append(line_id)
            notes_by_line = self._isy_gl_notes_by_line(line_ids)

        for key, entry in result:
            line_id = self._isy_gl_line_id(key)
            entry['note'] = notes_by_line.get(line_id) if line_id else None
        return result

    def _isy_gl_line_id(self, grouping_key):
        if not grouping_key or not isinstance(grouping_key, str) or 'balance_line' in grouping_key:
            return None
        try:
            parsed = json.loads(grouping_key)
        except (TypeError, ValueError):
            return None
        if isinstance(parsed, list) and len(parsed) > 1:
            return parsed[1]
        return None

    def _isy_gl_notes_by_line(self, line_ids):
        """Note for a ledger line, taken from the document named in the entry reference.

        Advance and expense entries store the request number in Reference.
        Purchase bills store the order number in Reference or in Source Document.
        """
        lines = self.env['account.move.line'].browse(line_ids).exists()
        if not lines:
            return {}

        moves = lines.move_id
        candidates_by_move = {move.id: self._isy_reference_candidates(move) for move in moves}
        references = {ref for candidates in candidates_by_move.values() for ref in candidates}
        companies = moves.company_id

        notes_by_reference = {}
        if references and 'employee.advance.expense' in self.env:
            domain = [('name', 'in', list(references))]
            if companies:
                domain.append(('company_id', 'in', companies.ids))
            for request in self.env['employee.advance.expense'].sudo().search(domain):
                note = self._isy_plain_note(request.x_studio_note)
                if request.name and note:
                    notes_by_reference[request.name] = note

        if references and 'purchase.order' in self.env and 'x_studio_notes_1' in self.env['purchase.order']._fields:
            domain = [('name', 'in', list(references))]
            if companies:
                domain.append(('company_id', 'in', companies.ids))
            for order in self.env['purchase.order'].sudo().search(domain):
                note = self._isy_plain_note(order.x_studio_notes_1)
                if order.name and note and order.name not in notes_by_reference:
                    notes_by_reference[order.name] = note

        purchase_note_by_move = self._isy_purchase_notes_by_move(moves)
        notes = {}
        for line in lines:
            note = None
            for reference in candidates_by_move.get(line.move_id.id, []):
                note = notes_by_reference.get(reference)
                if note:
                    break
            notes[line.id] = note or purchase_note_by_move.get(line.move_id.id)
        return notes

    def _isy_reference_candidates(self, move):
        candidates = []
        reference = (move.ref or '').strip()
        if reference:
            candidates.append(reference)
            if '[' in reference:
                base_reference = reference.split('[', 1)[0].strip()
                if base_reference:
                    candidates.append(base_reference)
        for origin in (move.invoice_origin or '').split(','):
            origin = origin.strip()
            if origin and origin not in candidates:
                candidates.append(origin)
        return candidates

    def _isy_purchase_notes_by_move(self, moves):
        line_model = self.env['account.move.line']
        if (
            'purchase.order' not in self.env
            or 'purchase_line_id' not in line_model._fields
            or 'x_studio_notes_1' not in self.env['purchase.order']._fields
        ):
            return {}
        purchase_lines = line_model.sudo().search([
            ('move_id', 'in', moves.ids),
            ('purchase_line_id', '!=', False),
        ])
        notes = {}
        for line in purchase_lines:
            if line.move_id.id in notes:
                continue
            note = self._isy_plain_note(line.purchase_line_id.order_id.x_studio_notes_1)
            if note:
                notes[line.move_id.id] = note
        return notes

    def _isy_plain_note(self, note):
        if not note:
            return None
        text = html2plaintext(note) if '<' in note else note
        text = ' '.join(text.split())
        return text or None
