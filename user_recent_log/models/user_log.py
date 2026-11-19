# -*- coding: utf-8 -*-

import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class UserRecentLog(models.Model):
    _name = 'user.recent.log'
    _description = 'User Recent Log'
    _order = 'last_visited_on desc'

    name = fields.Char('Record', compute='_compute_name')
    model = fields.Char('Model')
    res_id = fields.Integer('Res ID')
    last_visited_on = fields.Datetime('Last Visited On')
    user_id = fields.Many2one('res.users', 'User')
    activity = fields.Text('Activity')

    @api.depends('model', 'res_id')
    def _compute_name(self):
        for activity in self:
            record = activity._get_target_record()
            activity.name = record.display_name if record else False

    def _get_target_record(self):
        self.ensure_one()
        if not self.model or not self.res_id or self.model not in self.env:
            return self.env['user.recent.log']
        record = self.env[self.model].sudo().browse(self.res_id)
        return record if record.exists() else self.env[self.model]

    @api.model
    def get_record(self, model, res_id):
        if not model or model not in self.env:
            return self.env['user.recent.log']
        return self.env[model].sudo().browse(res_id)

    @api.model
    def get_recent_log(self, model, res_id, changes=False):
        if not model or not res_id or model == 'user.recent.log' or model not in self.env:
            return False
        record = self.get_record(model, res_id)
        if not changes and model != 'user.recent.log':
            self.sudo().create({
                'model': model,
                'res_id': res_id,
                'user_id': self.env.user.id,
                'last_visited_on': fields.Datetime.now(),
            })
        if changes and record.exists():
            response_text = 'Please find following User Activities: \n'
            _logger.debug('get_recent_log %s,%s %s', model, res_id, changes)
            recent_record = self.sudo().search([], order='id desc', limit=1)
            field_names = [name for name in changes if name in record._fields]
            if not field_names:
                return True
            fields_data = record.sudo().read(field_names)[0]
            for key, value in fields_data.items():
                response_text += '%s=%s\n' % (key, value)
            if recent_record:
                recent_record.activity = response_text
        return True

    def redirect_on_record(self):
        self.ensure_one()
        record = self._get_target_record()
        if not record:
            return False
        return {
            'type': 'ir.actions.act_window',
            'res_model': self.model,
            'res_id': self.res_id,
            'views': [(False, 'form')],
            'view_mode': 'form',
            'target': 'current',
        }
