# -*- coding: utf-8 -*-

from odoo import models


class IsyTicketingUrlMixin(models.AbstractModel):
    _name = 'isy.ticketing.url.mixin'
    _description = 'Ticketing record URL helper'

    def get_record_url(self):
        self.ensure_one()
        config = self.env['isy.ticketing.config'].sudo()._get_config()
        template = (config._url_template_for(self) or '').strip()
        return template.replace('{id}', str(self.id))
