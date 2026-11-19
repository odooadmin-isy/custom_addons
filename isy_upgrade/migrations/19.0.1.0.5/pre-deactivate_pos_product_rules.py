# -*- coding: utf-8 -*-


def migrate(cr, version):
    cr.execute(
        """
        UPDATE ir_rule
           SET active = false
         WHERE id IN (
                SELECT res_id
                  FROM ir_model_data
                 WHERE module = 'pos_restrict'
                   AND name IN (
                        'product_template_restrict',
                        'product_template_manager_restrict',
                        'product_product_restrict',
                        'product_product_manager_restrict'
                   )
               )
        """
    )
