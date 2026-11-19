# -*- coding: utf-8 -*-

from odoo import models
from odoo.exceptions import MissingError


class IrBinary(models.AbstractModel):
    _inherit = 'ir.binary'

    def _record_to_stream(self, record, field_name):
        try:
            return super()._record_to_stream(record, field_name)
        except FileNotFoundError:
            # POS cards request product.template image_128 via /web/image.
            # Core stats the filestore path and 500s when that thumbnail is
            # missing (restored DB with the file on another data_dir). The
            # product form uses image_1920, whose file may still be present.
            if (
                record._name == 'product.template'
                and field_name != 'image_1920'
                and 'image_1920' in record._fields
            ):
                try:
                    return super()._record_to_stream(record, 'image_1920')
                except FileNotFoundError:
                    pass
            raise MissingError(self.env._("The related attachment does not exist."))
