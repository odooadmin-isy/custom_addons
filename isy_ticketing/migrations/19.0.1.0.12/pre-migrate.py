# -*- coding: utf-8 -*-


def migrate(cr, version):
    """Drop communication templates created from the UI.

    The module data file installs the same templates. Leaving the UI copies
    would show each communication template twice.
    """
    cr.execute(
        """
        DELETE FROM mail_template t
         WHERE t.model = 'isy.communication.request'
           AND NOT EXISTS (
                SELECT 1
                  FROM ir_model_data d
                 WHERE d.model = 'mail.template'
                   AND d.res_id = t.id
                   AND d.module = 'isy_ticketing'
           )
        """
    )
    cr.execute(
        """
        DELETE FROM ir_model_data d
         WHERE d.model = 'mail.template'
           AND NOT EXISTS (
                SELECT 1 FROM mail_template t WHERE t.id = d.res_id
           )
        """
    )
