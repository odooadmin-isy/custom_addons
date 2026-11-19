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
from odoo import api, fields, models

from .month_line_mixin import MONTH_ACTUAL_DEPENDS, MONTH_TOTAL_DEPENDS


class Capex(models.Model):
    _name = 'budget.capex'
    _inherit = 'budget.monthly.report.mixin'
    _description = 'Capex Report'
    _order = 'sequence'

    name = fields.Char(string='Name')
    sequence = fields.Integer(string='Sequence')
    capex_type_id = fields.Many2one('budget.capex.type', string='Type', ondelete='cascade')
    budget_total = fields.Float(string='Budget', tracking=True)
    actual_total = fields.Float(string='Actual', compute='_compute_total', store=True, tracking=True)
    percentage = fields.Float(string='%', compute='_compute_total', tracking=True)
    jul_line_ids = fields.One2many('capex.july.line', 'capex_id', string='July')
    aug_line_ids = fields.One2many('capex.august.line', 'capex_id', string='August')
    sep_line_ids = fields.One2many('capex.september.line', 'capex_id', string='September')
    oct_line_ids = fields.One2many('capex.october.line', 'capex_id', string='October')
    nov_line_ids = fields.One2many('capex.november.line', 'capex_id', string='November')
    dec_line_ids = fields.One2many('capex.december.line', 'capex_id', string='December')
    jan_line_ids = fields.One2many('capex.january.line', 'capex_id', string='January')
    feb_line_ids = fields.One2many('capex.february.line', 'capex_id', string='February')
    mar_line_ids = fields.One2many('capex.march.line', 'capex_id', string='March')
    apr_line_ids = fields.One2many('capex.april.line', 'capex_id', string='April')
    may_line_ids = fields.One2many('capex.may.line', 'capex_id', string='May')
    jun_line_ids = fields.One2many('capex.june.line', 'capex_id', string='June')
    jul_total = fields.Float(string='JUL', compute='_compute_actual', store=True, tracking=True)
    aug_total = fields.Float(string='AUG', compute='_compute_actual', store=True, tracking=True)
    sep_total = fields.Float(string='SEP', compute='_compute_actual', store=True, tracking=True)
    oct_total = fields.Float(string='OCT', compute='_compute_actual', store=True, tracking=True)
    nov_total = fields.Float(string='NOV', compute='_compute_actual', store=True, tracking=True)
    dec_total = fields.Float(string='DEC', compute='_compute_actual', store=True, tracking=True)
    jan_total = fields.Float(string='JAN', compute='_compute_actual', store=True, tracking=True)
    feb_total = fields.Float(string='FEB', compute='_compute_actual', store=True, tracking=True)
    mar_total = fields.Float(string='MAR', compute='_compute_actual', store=True, tracking=True)
    apr_total = fields.Float(string='APR', compute='_compute_actual', store=True, tracking=True)
    may_total = fields.Float(string='MAY', compute='_compute_actual', store=True, tracking=True)
    jun_total = fields.Float(string='JUN', compute='_compute_actual', store=True, tracking=True)
    from_date = fields.Date(string='From', copy=False)
    to_date = fields.Date(string='To', copy=False)

    @api.depends(*MONTH_ACTUAL_DEPENDS)
    def _compute_actual(self):
        super()._compute_actual()

    @api.depends(*(MONTH_TOTAL_DEPENDS + ('budget_total',)))
    def _compute_total(self):
        super()._compute_total()


class CapexType(models.Model):
    _name = 'budget.capex.type'
    _description = 'Capex Type'
    _order = 'sequence'

    name = fields.Char(string='Name')
    sequence = fields.Integer(string='Sequence')


class CapexJulyLine(models.Model):
    _name = 'capex.july.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex July'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexAugustLine(models.Model):
    _name = 'capex.august.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex August'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexSeptemberLine(models.Model):
    _name = 'capex.september.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex September'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexOctoberLine(models.Model):
    _name = 'capex.october.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex October'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexNovemberLine(models.Model):
    _name = 'capex.november.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex November'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexDecemberLine(models.Model):
    _name = 'capex.december.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex December'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexJanuaryLine(models.Model):
    _name = 'capex.january.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex January'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexFebruaryLine(models.Model):
    _name = 'capex.february.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex February'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexMarchLine(models.Model):
    _name = 'capex.march.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex March'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexAprilLine(models.Model):
    _name = 'capex.april.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex April'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexMayLine(models.Model):
    _name = 'capex.may.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex May'

    capex_id = fields.Many2one('budget.capex', string='Capex')


class CapexJuneLine(models.Model):
    _name = 'capex.june.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Capex June'

    capex_id = fields.Many2one('budget.capex', string='Capex')
