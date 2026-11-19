# -*- coding: utf-8 -*-
from calendar import monthrange
from datetime import date

from odoo import Command, fields, models


def _as_label(value):
    if isinstance(value, (list, tuple)):
        return str(value[-1] if value else '')
    return str(value or '')


class ISYOpexOpening(models.TransientModel):
    _name = 'isy.opex.opening'
    _description = 'Generate Monthly Opex from Budgets'

    f_date = fields.Many2one('account.fiscal.year', 'Template', required=True)

    def generate_opex(self):
        for rec in self:
            account_ids = self.env['account.account'].sudo().search([
                ('internal_group', 'in', ('income', 'expense')),
            ])
            datas = self.env['budgetextension.budget'].sudo().search_read(
                [
                    ('start_date', '>=', rec.f_date.date_from),
                    ('end_date', '<=', rec.f_date.date_to),
                ],
                ['account_id', 'planned_amount_100', 'x_studio_type', 'name', 'group_id'],
            )
            year_start = rec.f_date.date_from.year
            year_end = rec.f_date.date_to.year
            opex_result = {}
            for account_id in account_ids:
                budget_data = [
                    row for row in datas
                    if row.get('account_id')
                    and row['account_id'][0] == account_id.id
                    and 'inactive' not in (row.get('name') or '').lower()
                ]
                sequence = 1
                if budget_data:
                    budget_data = budget_data[0]
                    budget_id = budget_data['id']
                    o_group = self.env['isy.opex.group'].search(
                        [('account_ids', 'in', account_id.id)],
                        limit=1,
                    )
                    studio_group = _as_label(budget_data.get('group_id'))
                    name = o_group.name or (('BUDGET-' + studio_group) if studio_group else 'Ungrouped')
                    sequence = o_group.sequence or 1
                    studio_type = _as_label(budget_data.get('x_studio_type'))
                    o_type = 'income' if 'income' in studio_type.lower() else 'expense'
                    budget_amount = budget_data['planned_amount_100'] or 0.0
                    if o_type == 'expense':
                        budget_amount *= -1
                else:
                    budget_id = False
                    o_group = self.env['isy.opex.group'].search(
                        [('account_ids', 'in', account_id.id)],
                        limit=1,
                    )
                    if (account_id.account_type or '').startswith('income'):
                        name = o_group.name or 'Inactive-Income'
                        o_type = 'income'
                    else:
                        name = o_group.name or 'Inactive-Expense'
                        o_type = 'expense'
                    budget_amount = 0.0
                month_commands = {}
                for month, year in (
                    (7, year_start), (8, year_start), (9, year_start), (10, year_start),
                    (11, year_start), (12, year_start), (1, year_end), (2, year_end),
                    (3, year_end), (4, year_end), (5, year_end), (6, year_end),
                ):
                    date_start, date_end = self._month_bounds(year, month)
                    month_commands[month] = [Command.create({
                        'account_id': account_id.id,
                        'budget_id': budget_id,
                        'date_start': date_start,
                        'date_end': date_end,
                        'budget_amount': budget_amount / 12.0,
                    })]
                existing = opex_result.get(name) or {}
                opex_result[name] = {
                    'name': name,
                    'sequence': sequence,
                    'f_date': rec.f_date.id,
                    'date_to_forreport': rec.f_date.date_to,
                    'o_type': self.env['isy.opex.type'].search([('type', '=', o_type)], limit=1).id,
                    'lines_july': month_commands[7] + (existing.get('lines_july') or []),
                    'lines_aug': month_commands[8] + (existing.get('lines_aug') or []),
                    'lines_sep': month_commands[9] + (existing.get('lines_sep') or []),
                    'lines_oct': month_commands[10] + (existing.get('lines_oct') or []),
                    'lines_nov': month_commands[11] + (existing.get('lines_nov') or []),
                    'lines_dec': month_commands[12] + (existing.get('lines_dec') or []),
                    'lines_jan': month_commands[1] + (existing.get('lines_jan') or []),
                    'lines_feb': month_commands[2] + (existing.get('lines_feb') or []),
                    'lines_mar': month_commands[3] + (existing.get('lines_mar') or []),
                    'lines_apr': month_commands[4] + (existing.get('lines_apr') or []),
                    'lines_may': month_commands[5] + (existing.get('lines_may') or []),
                    'lines_jun': month_commands[6] + (existing.get('lines_jun') or []),
                }
            if opex_result:
                self.env['isy.opex'].create(list(opex_result.values()))

    def _month_bounds(self, year, month):
        last_day = monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)
