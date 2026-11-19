from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    # Also declared on isy_hr_payroll. This module loads before
    # sale_purchase_inter_company_rules, so company form views that
    # already reference short_name can be validated during -u all.
    short_name = fields.Char(string='Short Name')
