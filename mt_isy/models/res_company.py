# -*- coding: utf-8 -*-
import base64
import os

from odoo import models
from odoo.tools.image import image_data_uri

_LOGO_PATH = os.path.join(
    os.path.dirname(__file__), '..', 'static', 'src', 'img', 'company_logo.png'
)


class ResCompany(models.Model):
    _inherit = 'res.company'

    def _report_logo_data_uri(self):
        """Data URI for the PDF letterhead logo.

        Company.logo is the partner image in the filestore. On these reports
        that value is empty, so the header image tag is skipped. Prefer the
        smaller logo_web copy, then the current company, then the letterhead
        file shipped with this module.
        """
        companies = (self | self.env.company).sudo().with_context(bin_size=False)
        for company in companies:
            logo = company.logo_web or company.logo
            if not logo:
                continue
            if isinstance(logo, str):
                logo = logo.encode()
            return image_data_uri(logo.replace(b'\n', b'').replace(b'\r', b''))
        if os.path.isfile(_LOGO_PATH):
            with open(_LOGO_PATH, 'rb') as logo_file:
                return image_data_uri(base64.b64encode(logo_file.read()))
        return ''
