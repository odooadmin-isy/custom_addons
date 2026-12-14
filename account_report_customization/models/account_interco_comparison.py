# -*- coding: utf-8 -*-
from odoo import models


class AccountIntercoComparisonReportHandler(models.AbstractModel):
    _name = 'account.interco.comparison.report.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'Intercompany Comparison Report Handler'
