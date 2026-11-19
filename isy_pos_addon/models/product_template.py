# -*- coding: utf-8 -*-

from odoo import api, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    def _can_return_content(self, field_name=None, access_token=None):
        """Allow POS UI to fetch template thumbnails.

        Odoo 19 POS cards request ``/web/image`` on ``product.template``,
        while core only sudoes ``image_128`` on ``product.product``. POS
        product loading uses ``bypass_access``, so cashiers still see the
        products, but ``pos_restrict`` record rules then 403 the image
        request. Newly uploaded images appear when the cashier can already
        read that template (for example a product they just created).
        """
        if (
            field_name in ('image_128', 'image_1920', 'image_1024', 'image_512', 'image_256')
            and self.sudo().available_in_pos
        ):
            return True
        return super()._can_return_content(field_name, access_token)

    @api.model
    def _load_pos_data_search_read(self, data, config):
        records = super()._load_pos_data_search_read(data, config)
        # An archived variant leaves product_variant_ids empty. The POS
        # then crashes in addLineToOrder because product_id is undefined.
        return [row for row in records if row.get('product_variant_ids')]
