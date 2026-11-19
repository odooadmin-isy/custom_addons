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
from odoo import fields, models


class BudgetGrouping(models.Model):
    _name = 'budgetextension.grouping'
    _description = 'Grouping'

    name = fields.Char(string='Group Name')
