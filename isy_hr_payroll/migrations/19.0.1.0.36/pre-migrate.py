# -*- coding: utf-8 -*-


def migrate(cr, version):
    """Keep the current version's department and job before those columns follow the employee."""
    cr.execute("""
        CREATE TABLE IF NOT EXISTS isy_employee_job_snapshot (
            employee_id integer PRIMARY KEY,
            department_id integer,
            job_id integer,
            job_title varchar
        )
    """)
    cr.execute("DELETE FROM isy_employee_job_snapshot")
    cr.execute("""
        INSERT INTO isy_employee_job_snapshot (employee_id, department_id, job_id, job_title)
        SELECT e.id, v.department_id, v.job_id, v.job_title
          FROM hr_employee e
          JOIN hr_version v ON v.id = e.current_version_id
    """)
