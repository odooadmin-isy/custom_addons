from odoo import api, fields, models, _
from odoo.exceptions import UserError


class CustomerInvoice(models.TransientModel):
    _name = 'create.customer.invoice'
    _description = 'Create Customer Invoice'

    customer_invoice_line_ids = fields.One2many('customer.invoice.line', 'customer_invoice_id')
    invoice_ids = fields.Many2many('account.move', readonly=True)
    x_invoice_date = fields.Date(string='Invoice Date', required=True)
    x_invoice_due_date = fields.Date(string='Due Date', required=True)
    x_date = fields.Date(string='Accounting Date', required=True)
    x_studio_other = fields.Boolean(string='Others')
    x_studio_td = fields.Boolean(string='TD Bank')
    invoice_ids_empty = fields.Boolean(
        string='Is Invoice List Empty',
        compute='_compute_invoice_ids_empty',
    )

    @api.depends('invoice_ids')
    def _compute_invoice_ids_empty(self):
        for record in self:
            record.invoice_ids_empty = not record.invoice_ids

    def _get_customer_journal(self):
        journals = self.env['account.journal'].search([
            ('type', '=', 'sale'),
            ('company_id', '=', self.env.company.id),
            ('name', 'ilike', 'Customer'),
        ])
        if len(journals) != 1:
            raise UserError(_(
                'There is not exactly one Customer journal. Please contact the Administrator.'
            ))
        return journals

    def _prepare_invoice_vals(self, partner, journal):
        self.ensure_one()
        vals = {
            'partner_id': partner.id,
            'move_type': 'out_invoice',
            'journal_id': journal.id,
            'invoice_date': self.x_invoice_date,
            'invoice_date_due': self.x_invoice_due_date,
            'date': self.x_date,
            'invoice_line_ids': [
                fields.Command.create(line._prepare_invoice_line_vals())
                for line in self.customer_invoice_line_ids
            ],
        }
        Move = self.env['account.move']
        studio_vals = {
            'x_studio_date_for_invoice': self.x_invoice_due_date,
            'x_studio_others': self.x_studio_other,
            'x_studio_td_bank': self.x_studio_td,
        }
        vals.update({
            field_name: value
            for field_name, value in studio_vals.items()
            if field_name in Move._fields
        })
        return vals

    def action_create_customer_invoice(self):
        self.ensure_one()
        partners = self.env['res.partner'].browse(self.env.context.get('active_ids', []))
        if not partners:
            raise UserError(_('Please select at least one customer.'))
        if not self.customer_invoice_line_ids:
            raise UserError(_('Please select at least one product.'))

        journal = self._get_customer_journal()
        invoices = self.env['account.move']
        for partner in partners:
            invoices |= self.env['account.move'].create(
                self._prepare_invoice_vals(partner, journal)
            )
        self.invoice_ids = invoices
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'create.customer.invoice',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }


class CustomerInvoiceLine(models.TransientModel):
    _name = 'customer.invoice.line'
    _description = 'Create Customer Invoice Line'

    customer_invoice_id = fields.Many2one('create.customer.invoice')
    name = fields.Text(string='Description', required=True)
    product_id = fields.Many2one('product.product', string='Product', required=True)
    quantity = fields.Float(
        string='Quantity',
        digits='Product Unit',
        required=True,
        default=1.0,
    )
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')

    @api.onchange('product_id')
    def _onchange_product(self):
        if not self.product_id:
            self.name = False
            return
        self.name = self.product_id.display_name
        if not self.uom_id or self.product_id.uom_id.category_id != self.uom_id.category_id:
            self.uom_id = self.product_id.uom_id

    def _prepare_invoice_line_vals(self):
        self.ensure_one()
        vals = {
            'product_id': self.product_id.id,
            'quantity': self.quantity,
            'name': self.name,
            'price_unit': self.product_id.lst_price,
        }
        if self.uom_id:
            vals['product_uom_id'] = self.uom_id.id
        income_account = (
            self.product_id.property_account_income_id
            or self.product_id.categ_id.property_account_income_categ_id
        )
        if income_account:
            vals['account_id'] = income_account.id
        return vals
