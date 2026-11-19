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
from odoo import models


class OpexReportWizard(models.TransientModel):
    _name = 'opex.report.wizard'
    _description = 'Opex Report Wizard'

    def get_report(self):
        docs = self.env['budget.opex'].search([], order='sequence asc')
        return self.env.ref('accounting_budget_extension_V7.report_budget_opex').report_action(docs)
