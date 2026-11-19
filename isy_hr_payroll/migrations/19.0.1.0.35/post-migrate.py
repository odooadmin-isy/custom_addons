# -*- coding: utf-8 -*-


def migrate(cr, version):
    """Departments and job positions are shared across companies."""
    cr.execute("UPDATE hr_department SET company_id = NULL")
    cr.execute("UPDATE hr_job SET company_id = NULL")
