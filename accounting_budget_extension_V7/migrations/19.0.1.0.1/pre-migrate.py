def migrate(cr, version):
    from odoo.addons.accounting_budget_extension_V7.hooks import align_x_studio_group_column

    align_x_studio_group_column(cr)
