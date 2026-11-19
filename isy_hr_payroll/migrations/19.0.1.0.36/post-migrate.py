# -*- coding: utf-8 -*-


def migrate(cr, version):
    """Copy the saved department and job onto the employee, then onto every version."""
    cr.execute("""
        SELECT 1
          FROM information_schema.columns
         WHERE table_name = 'hr_employee'
           AND column_name = 'department_id'
    """)
    if not cr.fetchone():
        return
    cr.execute("""
        UPDATE hr_employee e
           SET department_id = s.department_id,
               job_id = s.job_id,
               job_title = s.job_title
          FROM isy_employee_job_snapshot s
         WHERE e.id = s.employee_id
    """)
    cr.execute("""
        UPDATE hr_employee e
           SET is_custom_job_title = TRUE
          FROM hr_job j
         WHERE e.job_id = j.id
           AND COALESCE(e.job_title, '') <> ''
           AND position(e.job_title in j.name::text) = 0
    """)
    cr.execute("""
        UPDATE hr_version v
           SET department_id = e.department_id,
               job_id = e.job_id,
               job_title = e.job_title
          FROM hr_employee e
         WHERE v.employee_id = e.id
    """)
    cr.execute("DROP TABLE IF EXISTS isy_employee_job_snapshot")
