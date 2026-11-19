# -*- coding: utf-8 -*-


def migrate(cr, version):
    """Drop clinic templates created from the UI before the module records load.

    Those rows use __export__ xmlids. Leaving them in place would show two
    copies of each clinic template after the module data is installed.
    """
    cr.execute(
        """
        DELETE FROM mail_template t
         USING ir_model_data d
         WHERE d.model = 'mail.template'
           AND d.res_id = t.id
           AND d.module = '__export__'
           AND t.model = 'isy.clinic.request'
        """
    )
    cr.execute(
        """
        DELETE FROM ir_model_data d
         WHERE d.model = 'mail.template'
           AND d.module = '__export__'
           AND NOT EXISTS (
                SELECT 1 FROM mail_template t WHERE t.id = d.res_id
           )
        """
    )
