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


class Opex(models.Model):
    _name = 'budget.opex'
    _inherit = 'budget.monthly.report.mixin'
    _description = 'Opex Report'
    _order = 'sequence'

    name = fields.Char(string='Name')
    sequence = fields.Integer(string='Sequence')
    opex_type_id = fields.Many2one('budget.opex.type', string='Type', ondelete='cascade')
    budget_total = fields.Float(string='Budget', compute='_compute_budget', store=True, tracking=True)
    actual_total = fields.Float(string='Actual', compute='_compute_total', store=True, tracking=True)
    percentage = fields.Float(string='%', compute='_compute_total', tracking=True)
    jul_line_ids = fields.One2many('opex.july.line', 'opex_id', string='July')
    aug_line_ids = fields.One2many('opex.august.line', 'opex_id', string='August')
    sep_line_ids = fields.One2many('opex.september.line', 'opex_id', string='September')
    oct_line_ids = fields.One2many('opex.october.line', 'opex_id', string='October')
    nov_line_ids = fields.One2many('opex.november.line', 'opex_id', string='November')
    dec_line_ids = fields.One2many('opex.december.line', 'opex_id', string='December')
    jan_line_ids = fields.One2many('opex.january.line', 'opex_id', string='January')
    feb_line_ids = fields.One2many('opex.february.line', 'opex_id', string='February')
    mar_line_ids = fields.One2many('opex.march.line', 'opex_id', string='March')
    apr_line_ids = fields.One2many('opex.april.line', 'opex_id', string='April')
    may_line_ids = fields.One2many('opex.may.line', 'opex_id', string='May')
    jun_line_ids = fields.One2many('opex.june.line', 'opex_id', string='June')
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

    @api.depends('jul_line_ids.budget_amount', 'opex_type_id', 'opex_type_id.name')
    def _compute_budget(self):
        for rec in self:
            budget = sum(rec.jul_line_ids.mapped('budget_amount'))
            rec.budget_total = -(budget / 1000.0) if rec.opex_type_id.name == 'Expenses' else budget / 1000.0


class OpexType(models.Model):
    _name = 'budget.opex.type'
    _description = 'Opex Type'
    _order = 'sequence'

    name = fields.Char(string='Name')
    sequence = fields.Integer(string='Sequence')


class OpexJulyLine(models.Model):
    _name = 'opex.july.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex July'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexAugustLine(models.Model):
    _name = 'opex.august.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex August'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexSeptemberLine(models.Model):
    _name = 'opex.september.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex September'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexOctoberLine(models.Model):
    _name = 'opex.october.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex October'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexNovemberLine(models.Model):
    _name = 'opex.november.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex November'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexDecemberLine(models.Model):
    _name = 'opex.december.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex December'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexJanuaryLine(models.Model):
    _name = 'opex.january.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex January'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexFebruaryLine(models.Model):
    _name = 'opex.february.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex February'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexMarchLine(models.Model):
    _name = 'opex.march.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex March'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexAprilLine(models.Model):
    _name = 'opex.april.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex April'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexMayLine(models.Model):
    _name = 'opex.may.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex May'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )


class OpexJuneLine(models.Model):
    _name = 'opex.june.line'
    _inherit = 'budget.month.line.mixin'
    _description = 'Opex June'

    budget_id = fields.Many2one('budgetextension.budget', string='Budget')
    opex_id = fields.Many2one('budget.opex', string='Opex')
    budget_amount = fields.Float(
        related='budget_id.planned_amount',
        string='Budget Amount',
        tracking=True,
    )
