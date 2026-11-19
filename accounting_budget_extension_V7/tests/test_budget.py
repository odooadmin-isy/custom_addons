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

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import ValidationError
from odoo.tests import tagged


@tagged('post_install', '-at_install')
class TestExtendedBudget(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.account = cls.env['account.account'].create({
            'code': '1337',
            'name': 'STNI Account',
            'account_type': 'income',
        })
        fiscal_d = int(cls.env.company.fiscalyear_last_day)
        fiscal_m = int(cls.env.company.fiscalyear_last_month)
        cls.budget = cls.env['budgetextension.budget'].create({
            'name': 'STNI Test Budget',
            'end_date': datetime(2001, fiscal_m, fiscal_d),
            'start_date': datetime(2000, fiscal_m, fiscal_d) + timedelta(days=1),
            'account_id': cls.account.id,
            'planned_amount': 12000,
            'planned_amount_100': 12000,
            'percentage': 0,
        })

    def test_compute_state(self):
        fiscal_d = int(self.env.company.fiscalyear_last_day)
        fiscal_m = int(self.env.company.fiscalyear_last_month)

        past_budget = self.env['budgetextension.budget'].create({
            'name': 'STNI Past Budget',
            'end_date': self.budget.start_date - timedelta(days=1),
            'start_date': self.budget.start_date - timedelta(days=2),
            'account_id': self.account.id,
            'planned_amount': 12000,
            'planned_amount_100': 12000,
            'percentage': 0,
        })
        past_budget._compute_state()
        self.assertEqual(past_budget.state, '1')

        future_budget = self.env['budgetextension.budget'].create({
            'name': 'STNI Future Budget',
            'end_date': datetime(3000, fiscal_m, fiscal_d),
            'start_date': datetime(2999, fiscal_m, fiscal_d) + timedelta(days=1),
            'account_id': self.account.id,
            'planned_amount': 12000,
            'planned_amount_100': 12000,
            'percentage': 0,
        })
        future_budget._compute_state()
        self.assertEqual(future_budget.state, '3')

    def test_compute_duration_days(self):
        self.assertEqual(self.budget.duration_days, 365)

    def test_copy(self):
        budget = self.budget
        copy = budget.copy()
        copy2 = budget.copy()

        self.assertEqual(
            copy.name,
            'Copy of %s' % budget.name,
            "copy name should be 'Copy of STNI Test Budget'",
        )
        self.assertEqual(
            copy2.name,
            'Copy of %s (1)' % budget.name,
            "copy name should be 'Copy of STNI Test Budget (1)'",
        )
        self.assertEqual(
            copy.end_date + timedelta(days=1),
            copy2.start_date,
            'start date of copy2 should be the day after the end date of copy',
        )

    def test_python_constrains(self):
        fiscal_d = int(self.env.company.fiscalyear_last_day)
        fiscal_m = int(self.env.company.fiscalyear_last_month)

        with self.assertRaises(ValidationError):
            self.env['budgetextension.budget'].create({
                'name': 'STNI Overlap Budget',
                'end_date': datetime(2001, fiscal_m, fiscal_d),
                'start_date': datetime(2000, fiscal_m, fiscal_d) + timedelta(days=1),
                'account_id': self.account.id,
                'planned_amount': 12000,
                'planned_amount_100': 12000,
                'percentage': 0,
            })

        with self.assertRaises(ValidationError):
            self.env['budgetextension.budget'].create({
                'name': 'STNI Invalid Dates Budget',
                'start_date': datetime(2003, fiscal_m, fiscal_d),
                'end_date': datetime(2000, fiscal_m, fiscal_d) + timedelta(days=1),
                'account_id': self.account.id,
                'planned_amount': 12000,
                'planned_amount_100': 12000,
                'percentage': 0,
            })
