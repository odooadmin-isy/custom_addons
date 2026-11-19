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


class CapexReportWizard(models.TransientModel):
    _name = 'capex.report.wizard'
    _description = 'Capex Report Wizard'

    def get_report(self):
        docs = self.env['budget.capex'].search([], order='sequence asc')
        return self.env.ref('accounting_budget_extension_V7.report_budget_capex').report_action(docs)
