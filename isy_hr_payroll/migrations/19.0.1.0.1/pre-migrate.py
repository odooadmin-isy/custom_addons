def migrate(cr, version):
    from odoo.addons.isy_hr_payroll.hooks import drop_varchar_version_department

    drop_varchar_version_department(cr)
