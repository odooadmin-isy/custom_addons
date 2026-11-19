# -*- coding: utf-8 -*-
from odoo import fields, models


class BudgetCategory(models.Model):
    _name = 'budget.category'
    _description = 'Budget Category'

    name = fields.Char(string='Budget Category', translate=True, required=True)
