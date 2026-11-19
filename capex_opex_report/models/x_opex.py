# -*- coding: utf-8 -*-
from dateutil.relativedelta import relativedelta

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools.translate import _


class XOpexWizard(models.TransientModel):
    _name = 'x_opex.wizard'
    _description = 'Generate Studio Opex Lines'

    month_for = fields.Selection([
        ('07', 'July'),
        ('08', 'August'),
        ('09', 'September'),
        ('10', 'October'),
        ('11', 'November'),
        ('12', 'December'),
        ('01', 'January'),
        ('02', 'February'),
        ('03', 'March'),
        ('04', 'April'),
        ('05', 'May'),
        ('06', 'June'),
    ], string='Month For', required=True)

    def action_create_line(self):
        self.ensure_one()
        if self.month_for == '07':
            raise UserError(_(
                'You cannot generate opex lines automatically for month July. '
                'You will need to generate them manually.'
            ))
        if 'x_opex' not in self.env:
            raise UserError(_('The Studio Opex model (x_opex) is not installed.'))
        opex_objs = self.env['x_opex'].browse(self.env.context.get('active_ids') or [])
        if not opex_objs:
            raise UserError(_('No Opex records selected.'))
        line_field = opex_objs._fields.get('x_opex_july')
        if not line_field or not line_field.comodel_name:
            raise UserError(_('The Studio Opex line model is not available.'))
        line_model = self.env[line_field.comodel_name]
        opex_data = []
        for opex_obj in opex_objs:
            opex_lines = self._get_opex_line(opex_obj, int(self.month_for))
            if opex_lines:
                continue
            opex_lines_prev = self._get_opex_line(opex_obj, int(self.month_for) - 1)
            for line in opex_lines_prev:
                from_date = (line.x_to_date + relativedelta(months=1)).replace(day=1)
                to_date = ((line.x_to_date + relativedelta(months=2)).replace(day=1)) - relativedelta(days=1)
                opex_data.append({
                    'x_account_id': line.x_account_id.id,
                    'x_budget': line.x_budget.id,
                    'x_from_date': from_date,
                    'x_to_date': to_date,
                    'x_opex': opex_obj.id,
                })
        if opex_data:
            opex_lines.create(opex_data)

    def _get_opex_line(self, opex_obj, month_for):
        mapping = {
            7: 'x_opex_july',
            8: 'x_opex_august',
            9: 'x_opex_september',
            10: 'x_opex_october',
            11: 'x_opex_november',
            12: 'x_opex_december',
            0: 'x_opex_december',
            1: 'x_opex_january',
            2: 'x_opex_february',
            3: 'x_opex_march',
            4: 'x_opex_april',
            5: 'x_opex_may',
            6: 'x_opex_june',
        }
        field_name = mapping.get(month_for)
        if not field_name or field_name not in opex_obj._fields:
            return self.env['x_opex']
        return opex_obj[field_name]
