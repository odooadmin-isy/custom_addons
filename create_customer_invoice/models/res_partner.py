from odoo import models, _
from odoo.exceptions import UserError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def action_open_create_customer_invoice(self):
        if not self:
            raise UserError(_('Please select at least one customer.'))
        return {
            'name': _('Create Invoice'),
            'type': 'ir.actions.act_window',
            'res_model': 'create.customer.invoice',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                **self.env.context,
                'active_ids': self.ids,
                'active_model': 'res.partner',
                'active_id': self[:1].id,
            },
        }
