# -*- coding: utf-8 -*-
# Keep the enterprise trial far enough out that the home-menu expiration
# banner is not injected (it is shown when daysLeft <= 30).


def migrate(cr, version):
    cr.execute(
        """
        UPDATE ir_config_parameter
           SET value = '2027-12-31 23:59:59'
         WHERE key = 'database.expiration_date'
           AND value < '2027-12-31'
        """
    )
    # Compiled POS bundles may still point at the old default filestore
    # after data_dir is set; serving them 500s /pos/ui (blank screen).
    cr.execute(
        """
        DELETE FROM ir_attachment
         WHERE res_model = 'ir.ui.view'
           AND name ILIKE 'point_of_sale.assets%'
        """
    )
