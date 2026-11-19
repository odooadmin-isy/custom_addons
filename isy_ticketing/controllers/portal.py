# -*- coding: utf-8 -*-

import logging

import requests

from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo.http import request

_logger = logging.getLogger(__name__)


class CustomerPortal(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        user = request.env.user
        partner_id = user.partner_id.id

        def _count(model, domain):
            Model = request.env[model]
            if not Model.has_access('read'):
                return 0
            return Model.search_count(domain)

        if 'maintenance_requests_count' in counters:
            values['maintenance_requests_count'] = _count(
                'isy.ticketing.requests',
                [
                    ('key_type', '=', 'maintenance'),
                    '|',
                    ('create_uid', '=', user.id),
                    ('message_partner_ids', 'in', [partner_id]),
                ],
            )
        if 'technology_requests_count' in counters:
            values['technology_requests_count'] = _count(
                'isy.technology.request',
                [
                    ('key_type', '=', 'technology'),
                    '|',
                    ('create_uid', '=', user.id),
                    ('message_partner_ids', 'in', [partner_id]),
                ],
            )
        if 'transportation_requests_count' in counters:
            values['transportation_requests_count'] = _count(
                'isy.ticketing.requests',
                [
                    ('key_type', '=', 'transportation'),
                    '|',
                    '|',
                    ('create_uid', '=', user.id),
                    ('user_ids', 'in', [user.id]),
                    ('driver_id', '=', user.id),
                ],
            )
        if 'schedule_requests_count' in counters:
            values['schedule_requests_count'] = _count(
                'isy.ticketing.requests',
                [('key_type', '=', 'schedule'), ('create_uid', '=', user.id)],
            )
        if 'audio_requests_count' in counters:
            values['audio_requests_count'] = _count(
                'isy.audio.request',
                [
                    ('key_type', '=', 'audio'),
                    '|',
                    ('create_uid', '=', user.id),
                    ('message_partner_ids', 'in', [partner_id]),
                ],
            )
        if 'clinic_requests_count' in counters:
            values['clinic_requests_count'] = _count(
                'isy.clinic.request',
                [
                    '|',
                    ('assign_person_id.assign_person_email', '=', user.login),
                    '|',
                    ('first_approver_id.work_email', '=', user.login),
                    '|',
                    ('second_approver_id.work_email', '=', user.login),
                    '&',
                    ('create_uid', '=', user.id),
                    ('message_partner_ids', 'in', [partner_id]),
                ],
            )
        if 'communication_requests_count' in counters:
            values['communication_requests_count'] = _count(
                'isy.communication.request',
                [
                    '|',
                    ('assign_person_id.assign_person_email', '=', user.login),
                    '|',
                    ('approver_id.login', '=', user.login),
                    '&',
                    ('create_uid', '=', user.id),
                    ('message_partner_ids', 'in', [partner_id]),
                ],
            )
        if 'vehicle_generator_logbooks_count' in counters:
            values['vehicle_generator_logbooks_count'] = _count('vehicle.generator.logbook', [])
        if 'generator_usage_logbooks_count' in counters:
            values['generator_usage_logbooks_count'] = _count('generator.usage.logbook', [])
        if 'transportation_logbooks_count' in counters:
            values['transportation_logbooks_count'] = _count('transportation.logbook', [])
        if 'stationery_requests_count' in counters:
            values['stationery_requests_count'] = 0
            emp = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)
            if emp.barcode:
                try:
                    response = requests.get(
                        'https://stationery.isyedu.org/stationery_number.php?user_id=%s' % emp.barcode,
                        timeout=5,
                    )
                    values['stationery_requests_count'] = int(response.json())
                except Exception:
                    _logger.debug('Could not fetch stationery request count', exc_info=True)
        return values
