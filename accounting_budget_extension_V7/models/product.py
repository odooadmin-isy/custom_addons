# -*- coding: utf-8 -*-
##############################################################################
#
# Copyright (c) 2018 brain-tec AG (http://www.braintec-group.com)
# All Right Reserved
#
# See LICENSE file for full licensing details.
#
# Modified for Odoo 19 by ISY (https://www.isyedu.org)
#
##############################################################################
from datetime import datetime, timedelta

from odoo import api, fields, models
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT

from .month_line_mixin import get_posted_balance


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    @api.model
    def _company_fiscalyear_date(self, year):
        company = self.env.company
        return datetime.strptime(
            '%04d-%02d-%02d' % (
                int(year),
                int(company.fiscalyear_last_month),
                int(company.fiscalyear_last_day),
            ),
            DEFAULT_SERVER_DATE_FORMAT,
        )

    @api.model
    def _default_start_date(self):
        now = datetime.now()
        e_fiscal_date = self._company_fiscalyear_date(now.year)
        if now < e_fiscal_date:
            temp = self._company_fiscalyear_date(now.year - 1)
        else:
            temp = e_fiscal_date
        return (temp + timedelta(days=1)).date()

    @api.model
    def _default_end_date(self):
        now = datetime.now()
        e_fiscal_date = self._company_fiscalyear_date(now.year)
        if now < e_fiscal_date:
            return e_fiscal_date.date()
        return self._company_fiscalyear_date(now.year + 1).date()

    account_id = fields.Many2one('account.account', string='Account')
    start_date = fields.Date(string='Start Date', default=_default_start_date)
    end_date = fields.Date(string='End Date', default=_default_end_date)
    x_studio_field_Gs0md = fields.Float(string='Planned Amount')
    practical_amount = fields.Float(
        compute='_compute_practical_amount',
        string='Practical Amount',
        digits=0,
    )
    different_amount = fields.Float(
        compute='_compute_different_amount',
        string='Different Amount',
        digits=0,
    )

    @api.depends('x_studio_field_Gs0md', 'practical_amount')
    def _compute_different_amount(self):
        for line in self:
            line.different_amount = (line.x_studio_field_Gs0md or 0.0) - line.practical_amount

    @api.depends('account_id', 'start_date', 'end_date')
    def _compute_practical_amount(self):
        for line in self:
            line.practical_amount = get_posted_balance(
                line.env,
                line.account_id.id,
                line.start_date,
                line.end_date,
            )
