# -*- coding: utf-8 -*-

from odoo import http, _
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager


class CustomerPortal(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if 'holidays_count' in counters and request.env.user.portal_employee_leave:
            values['holidays_count'] = request.env['hr.leave'].sudo().search_count([
                ('employee_id.user_id', '=', request.env.user.id),
            ])
        elif 'holidays_count' in counters:
            values['holidays_count'] = 0
        return values

    @http.route(
        ['/my/leave_request', '/my/leave_request/page/<int:page>'],
        type='http',
        auth='user',
        website=True,
    )
    def portal_my_leave_request(self, page=1, sortby=None, **kw):
        if not request.env.user.portal_employee_leave:
            return request.render(
                'odoo_leave_request_portal_employee.not_allowed_leave_request'
            )

        values = self._prepare_portal_layout_values()
        domain = [('employee_id.user_id', '=', request.env.user.id)]
        holidays_count = request.env['hr.leave'].sudo().search_count(domain)
        pager = portal_pager(
            url='/my/leave_request',
            url_args={'sortby': sortby},
            total=holidays_count,
            page=page,
            step=self._items_per_page,
        )
        sortings = {
            'date': {'label': _('Newest'), 'order': 'date_from desc'},
        }
        order = sortings.get(sortby, sortings['date'])['order']
        holidays = request.env['hr.leave'].sudo().search(
            domain,
            order=order,
            limit=self._items_per_page,
            offset=pager['offset'],
        )
        values.update({
            'holidays': holidays,
            'page_name': 'holidays',
            'sortings': sortings,
            'sortby': sortby,
            'pager': pager,
            'default_url': '/my/leave_request',
        })
        return request.render(
            'odoo_leave_request_portal_employee.display_leave_request',
            values,
        )
