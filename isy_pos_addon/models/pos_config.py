# -*- coding: utf-8 -*-
from odoo import api, models, fields

# pos_hr stores these on pos.config. Reading them as a cashier prefetches
# every hr.employee column, including private fields the cashier cannot see.
_POS_EMPLOYEE_FIELDS = (
    'minimal_employee_ids',
    'basic_employee_ids',
    'advanced_employee_ids',
)

class PosConfig(models.Model):
    _inherit = 'pos.config'

    @api.model
    def _load_pos_data_fields(self, config):
        fields_to_load = super()._load_pos_data_fields(config)
        if not fields_to_load:
            fields_to_load = list(self.fields_get(attributes=()))
        hidden = [name for name in _POS_EMPLOYEE_FIELDS if name in self._fields]
        return [name for name in fields_to_load if name not in hidden]

    @api.model
    def _load_pos_data_read(self, records, config):
        result = super()._load_pos_data_read(records, config)
        employee_fields = [name for name in _POS_EMPLOYEE_FIELDS if name in self._fields]
        if not result or not employee_fields:
            return result
        sudo_values = {
            row['id']: row
            for row in records.sudo().read(employee_fields, load=False)
        }
        for row in result:
            extra = sudo_values.get(row['id'])
            if not extra:
                continue
            for name in employee_fields:
                row[name] = extra[name]
        return result

    is_vendor_payment = fields.Boolean(string='Is Vendor Payment')
    vendor_id = fields.Many2one('res.partner', string='Vendor')
    commission_percentage = fields.Float(string='Commission Percentage')
    commission_journal_id = fields.Many2one('account.journal', string='Commission Journal')
    pos_payment_account_id = fields.Many2one('account.account', string='POS Payment Account')
    adjustment_account_id = fields.Many2one('account.account', string='Adjustment Account')
    vendor_control_account_id = fields.Many2one('account.account', string='Vendor Control Account')
    show_product_price = fields.Boolean(
        string='Show Product Prices',
        help='Show product prices on Point of Sale product cards. '
             'When Flexible Pricelists are enabled, the displayed price follows '
             'the current order pricelist.',
        default=True,
    )
    show_closing_cash_count = fields.Boolean(
        string='Show Closing Cash Count',
        help='Show the cash and payment count boxes on the Closing Register. '
             'When disabled, counted amounts are filled with the expected totals.',
        default=True,
    )
