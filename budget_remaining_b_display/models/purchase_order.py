# -*- coding: utf-8 -*-

from odoo import api, fields, models


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    company_currency_id = fields.Many2one(
        related='company_id.currency_id',
        string='Company Currency',
    )
    practical_amount = fields.Float(
        compute='_compute_practical_amount',
        string='Practical Amount',
        digits=0,
    )
    planned_amount = fields.Float(
        compute='_compute_planned_amount',
        string='Planned Amount',
        digits=0,
    )
    amount_difference = fields.Float(
        compute='_compute_difference',
        string='Remaining Balance',
        digits=0,
    )

    def _get_line_budget_date(self):
        self.ensure_one()
        if not self.date_planned:
            return False
        return fields.Datetime.to_datetime(self.date_planned).date()

    def _get_line_budget(self):
        """Return the matching operating or capital budget for this PO line."""
        self.ensure_one()
        date_planned = self._get_line_budget_date()
        product = self.product_id
        if not product or not date_planned:
            return False

        model_name = False
        account = False
        if product.property_account_expense_id:
            account = product.property_account_expense_id
            model_name = 'budgetextension.budget'
        elif product.categ_id.property_account_expense_categ_id:
            account = product.categ_id.property_account_expense_categ_id
            model_name = 'budgetextension.budget'
        elif 'asset_category_id' in product._fields and product.asset_category_id:
            account = product.asset_category_id.account_asset_id
            model_name = 'capital.budget'

        if not account or not model_name or model_name not in self.env:
            return False

        domain = [
            ('start_date', '<=', date_planned),
            ('end_date', '>=', date_planned),
            ('state', '=', '2'),
            ('planned_amount', '>', 0),
            ('account_id', '=', account.id),
        ]
        return self.env[model_name].search(domain, limit=1)

    @api.depends(
        'product_id',
        'date_planned',
        'product_id.property_account_expense_id',
        'product_id.categ_id.property_account_expense_categ_id',
    )
    def _compute_planned_amount(self):
        for line in self:
            budget = line._get_line_budget()
            line.planned_amount = abs(budget.sudo().planned_amount) if budget else 0.0

    @api.depends(
        'product_id',
        'date_planned',
        'product_id.property_account_expense_id',
        'product_id.categ_id.property_account_expense_categ_id',
    )
    def _compute_practical_amount(self):
        for line in self:
            budget = line._get_line_budget()
            line.practical_amount = abs(budget.sudo().practical_amount) if budget else 0.0

    @api.depends('planned_amount', 'practical_amount')
    def _compute_difference(self):
        for line in self:
            line.amount_difference = line.planned_amount - line.practical_amount
