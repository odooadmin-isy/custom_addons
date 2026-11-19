# -*- coding: utf-8 -*-
import datetime
import logging

from dateutil.relativedelta import relativedelta

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools.translate import _

_logger = logging.getLogger(__name__)


class XCapexWizard(models.TransientModel):
    _name = 'x_capex.wizard'
    _description = 'Generate Studio Capex Lines'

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
    year_for = fields.Char(
        'Year For',
        default=lambda self: str(datetime.date.today().year),
        required=True,
    )

    def action_create_line(self):
        self.ensure_one()
        if 'x_capex' not in self.env:
            raise UserError(_('The Studio Capex model (x_capex) is not installed.'))
        capex_objs = self.env['x_capex'].browse(self.env.context.get('active_ids') or [])
        if not capex_objs:
            raise UserError(_('No Capex records selected.'))
        line_field = capex_objs._fields.get('x_capex_july')
        if not line_field or not line_field.comodel_name:
            raise UserError(_('The Studio Capex line model is not available.'))
        line_model = self.env[line_field.comodel_name]
        capex_data = []
        non_group = []
        for capex_obj in capex_objs:
            capex_lines = self._get_capex_line(capex_obj, int(self.month_for))
            if capex_lines:
                continue
            date_from = datetime.date.today().replace(
                day=1, month=int(self.month_for), year=int(self.year_for),
            )
            date_to = (date_from + relativedelta(months=1)) - relativedelta(days=1)
            capex_group_ids = self.env['x.capex.group'].search([
                ('name', 'ilike', capex_obj.x_name),
            ])
            if not capex_group_ids:
                non_group.append(capex_obj.x_name)
            account_ids = capex_group_ids.sudo().account_ids
            if capex_obj.x_type != '1income':
                account_ids |= self.env['account.account'].search([('workinprocess', '=', True)])
            for acc in account_ids:
                capex_data.append({
                    'x_account_id': acc.id,
                    'x_from_date': date_from,
                    'x_to_date': date_to,
                    'x_capex': capex_obj.id,
                })
        if non_group:
            _logger.debug('There is no Capex Group mapping for "%s".', ', '.join(non_group))
        if capex_data:
            capex_lines.create(capex_data)

    def _get_capex_line(self, capex_obj, month_for):
        mapping = {
            7: 'x_capex_july',
            8: 'x_capex_august',
            9: 'x_capex_september',
            10: 'x_capex_october',
            11: 'x_capex_november',
            12: 'x_capex_december',
            0: 'x_capex_december',
            1: 'x_capex_january',
            2: 'x_capex_february',
            3: 'x_capex_march',
            4: 'x_capex_april',
            5: 'x_capex_may',
            6: 'x_capex_june',
        }
        field_name = mapping.get(month_for)
        if not field_name or field_name not in capex_obj._fields:
            return self.env['x_capex']
        return capex_obj[field_name]


class XCapexGroup(models.Model):
    _name = 'x.capex.group'
    _description = 'Capex Group'
    _order = 'sequence, id'

    def _get_group_budget_ccm_user(self):
        group = self.env.ref('capex_opex_report.group_budget_ccm_user_capex', raise_if_not_found=False)
        if group:
            return [('id', 'in', group.user_ids.ids)]
        return []

    name = fields.Char('Name', required=True)
    account_ids = fields.Many2many('account.account', string='Accounts')
    sequence = fields.Integer('Sequence', default=1)
    user_ids = fields.Many2many(
        'res.users',
        string='Allowed Users',
        domain=_get_group_budget_ccm_user,
    )
