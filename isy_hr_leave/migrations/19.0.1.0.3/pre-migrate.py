def migrate(cr, version):
    from odoo.addons.isy_hr_leave.hooks import prepare_hr_leave_studio_columns

    prepare_hr_leave_studio_columns(cr)
