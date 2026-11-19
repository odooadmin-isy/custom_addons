# -*- coding: utf-8 -*-

from odoo import models, fields, api


class PartnerCardBalance(models.TransientModel):
    _name = 'partner.card.balance'
    _description = 'Partner Card Balance'
    _order = 'name'

    name = fields.Char(string='Name', related='partner_id.name')
    partner_id = fields.Many2one('res.partner', string='Partner', required=True)
    student_number = fields.Char(string='Student Number', compute='_compute_student_number')
    balance = fields.Float(string='Balance', related='partner_id.card_balance')
    barcode = fields.Char(string='Barcode', related='partner_id.card_barcode')

    @api.depends('partner_id')
    def _compute_student_number(self):
        for rec in self:
            partner = rec.partner_id
            rec.student_number = partner.student_number if partner and 'student_number' in partner._fields else False


class PartnerCardBalanceWizard(models.TransientModel):
    _name = 'partner.card.balance.wizard'
    _description = 'Partner Card Balance Wizard'

    barcode = fields.Char(string='Barcode', required=True)

    def action_search(self):
        self.ensure_one()
        barcode = self.barcode.lstrip('0')
        partner = self.env['res.partner'].search([('card_barcode', '=', barcode)], limit=1)
        if not partner:
            return False

        partner_card_balance = self.env['partner.card.balance'].sudo().create({
            'partner_id': partner.id,
        })

        view_id = self.env.ref('isy_pos_addon.view_partner_card_balance_tree')
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'list',
            'res_model': 'partner.card.balance',
            'views': [(view_id.id, 'list')],
            'res_id': partner_card_balance.id,
            'domain': [('id', '=', partner_card_balance.id)],
            'context': {'active_test': False},
            'target': 'new',
        }
