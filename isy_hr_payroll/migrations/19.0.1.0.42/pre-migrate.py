# -*- coding: utf-8 -*-


def migrate(cr, version):
    """Restore contracts archived only because the hire date matches the start date.

    The upgrade created an empty employee version on the hire date. When that
    date is also the contract start, both versions share one effective date.
    The contract is the version that has a start date, so it stays active and
    the empty version is archived.
    """
    if not version:
        return
    cr.execute(
        """
        CREATE TEMP TABLE hr_version_contract_restore ON COMMIT DROP AS
        SELECT contract.id AS contract_id,
               empty.id AS empty_id,
               contract.employee_id
          FROM hr_version contract
          JOIN hr_employee employee ON employee.id = contract.employee_id
          JOIN hr_version empty
            ON empty.employee_id = contract.employee_id
           AND empty.company_id IS NOT DISTINCT FROM contract.company_id
           AND empty.date_version = contract.date_version
           AND empty.id <> contract.id
           AND empty.active
           AND empty.contract_date_start IS NULL
         WHERE employee.active
           AND NOT contract.active
           AND contract.contract_date_start IS NOT NULL
           AND employee.create_date::date = contract.date_version
           AND contract.date_version = contract.contract_date_start
        """
    )
    cr.execute(
        """
        UPDATE hr_version
           SET active = FALSE,
               contract_status = 'cancelled'
         WHERE id IN (SELECT empty_id FROM hr_version_contract_restore)
        """
    )
    cr.execute(
        """
        UPDATE hr_version
           SET active = TRUE,
               contract_status = CASE
                    WHEN contract_date_end IS NOT NULL AND contract_date_end <= CURRENT_DATE THEN 'expired'
                    WHEN contract_date_start > CURRENT_DATE THEN 'new'
                    ELSE 'running'
               END
         WHERE id IN (SELECT contract_id FROM hr_version_contract_restore)
        """
    )
    cr.execute(
        """
        UPDATE hr_employee employee
           SET current_version_id = chosen.id
          FROM (
                SELECT DISTINCT ON (version.employee_id)
                       version.employee_id,
                       version.id
                  FROM hr_version version
                 WHERE version.active
                   AND version.date_version <= CURRENT_DATE
                   AND version.employee_id IN (
                        SELECT employee_id FROM hr_version_contract_restore
                   )
                 ORDER BY version.employee_id, version.date_version DESC, version.id DESC
          ) chosen
         WHERE employee.id = chosen.employee_id
        """
    )
