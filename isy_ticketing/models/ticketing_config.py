# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.translate import _


class IsyTicketingConfig(models.Model):
    _name = 'isy.ticketing.config'
    _description = 'Ticketing Configuration'

    name = fields.Char(default='Record URL', required=True)
    facility_url = fields.Char(
        string='Facility Request',
        default='https://sas.isyedu.org/web#id={id}&model=isy.ticketing.requests&view_type=form',
        help='Use {id} as the request id placeholder.',
    )
    technology_url = fields.Char(
        string='Technology Request',
        default='https://sas.isyedu.org/web#id={id}&model=isy.technology.request&view_type=form',
        help='Use {id} as the request id placeholder.',
    )
    transportation_url = fields.Char(
        string='Transportation Request',
        default='https://sas.isyedu.org/web#id={id}&model=isy.ticketing.requests&view_type=form',
        help='Use {id} as the request id placeholder.',
    )
    schedule_url = fields.Char(
        string='Schedule Request',
        default='https://sas.isyedu.org/web#id={id}&model=isy.ticketing.requests&view_type=form',
        help='Use {id} as the request id placeholder.',
    )
    audio_url = fields.Char(
        string='Audio / Visual Request',
        default='https://sas.isyedu.org/web#id={id}&model=isy.audio.request&view_type=form',
        help='Use {id} as the request id placeholder.',
    )
    clinic_url = fields.Char(
        string='Clinic Request',
        default='https://sas.isyedu.org/web#id={id}&model=isy.clinic.request&view_type=form',
        help='Use {id} as the request id placeholder.',
    )
    communication_url = fields.Char(
        string='Communication Request',
        default='https://sas.isyedu.org/web#id={id}&model=isy.communication.request&view_type=form',
        help='Use {id} as the request id placeholder.',
    )
    stationary_url = fields.Char(
        string='Stationery Request',
        default='http://stationery.isyedu.org/login.php?email={email}&staff_id={staff_id}',
        help='Use {email} and {staff_id} as placeholders.',
    )

    @api.model
    def _get_config(self):
        config = self.search([], limit=1)
        if not config:
            config = self.create({})
        return config

    @api.model
    def action_open_config(self):
        config = self._get_config()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Record URL'),
            'res_model': self._name,
            'res_id': config.id,
            'view_mode': 'form',
            'target': 'current',
            'views': [(False, 'form')],
        }

    @api.model
    def get_stationary_redirect_url(self, user=None):
        user = user or self.env.user
        employee = self.env['hr.employee'].sudo().search(
            [('user_id', '=', user.id)], limit=1,
        )
        template = (self._get_config().stationary_url or '').strip()
        if not template:
            template = 'http://stationery.isyedu.org/login.php?email={email}&staff_id={staff_id}'
        return template.replace('{email}', user.login or '').replace(
            '{staff_id}', employee.barcode or '',
        )

    def _url_template_for(self, record):
        self.ensure_one()
        if record._name == 'isy.ticketing.requests':
            return {
                'maintenance': self.facility_url,
                'transportation': self.transportation_url,
                'schedule': self.schedule_url,
                'planning': self.facility_url,
            }.get(record.key_type) or self.facility_url
        return {
            'isy.technology.request': self.technology_url,
            'isy.audio.request': self.audio_url,
            'isy.clinic.request': self.clinic_url,
            'isy.communication.request': self.communication_url,
        }.get(record._name) or ''

    @api.model_create_multi
    def create(self, vals_list):
        existing = self.search([], limit=1)
        if existing:
            existing.write(vals_list[0])
            return existing
        return super().create(vals_list)

    def unlink(self):
        raise UserError(_('Ticketing Configuration cannot be deleted.'))
