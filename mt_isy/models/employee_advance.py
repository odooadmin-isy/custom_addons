# -*- coding: utf-8 -*-
import time

from odoo import api, fields, models, tools, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_compare, float_is_zero
import logging
_logger = logging.getLogger(__name__)

class AdvanceExpenseClearanceLine(models.Model):
    _name = "advance.expense.clearance.line"
    _description = "Advance Expense Clearance Line"

    @api.depends('unit_amount', 'quantity')
    def _compute_total_line_expense(self):
        for rec in self:
            amount_line = rec.unit_amount * rec.quantity
            rec.total_amount = amount_line

    product_id = fields.Many2one('product.product', string='Expense')
    product_uom_id = fields.Many2one('uom.uom', string='Unit of Measure', required=True, readonly=True, default=lambda self: self.env['uom.uom'].search([], limit=1, order='id'))
    unit_amount = fields.Float(string='Unit Price', required=True, digits='Product Price')
    quantity = fields.Float(required=True, digits='Product Unit of Measure', default=1)
    description = fields.Char(string='Description', required=True)
    total_amount = fields.Float(string='Subtotal', compute='_compute_total_line_expense', digits='Account')
    currency_id = fields.Many2one('res.currency', string='Currency', related='advance_id.currency_id', readonly=True, store=True)
    advance_id = fields.Many2one('employee.advance.expense', string="Advance Expense Report")
    employee_id = fields.Many2one('hr.employee', required=True, string="Employee", related='advance_id.employee_id')
    name = fields.Char(
        string='Number',
        related='advance_id.name',
        readonly=1,
    )
    state = fields.Selection(
        related='advance_id.state',
    )
    reambursment = fields.Boolean(
        string='Reimbursement',
        default=False,
    )
    cls_move_id = fields.Many2one('account.move', string='Cls JE', readonly=True)

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for rec in self:
            rec.description = rec.product_id.name
            if rec.advance_id.company_id.currency_id != rec.advance_id.currency_id:
                amount = rec.advance_id.company_id.currency_id._convert(
                from_amount=rec.product_id.standard_price,
                to_currency=rec.advance_id.currency_id,
                company=self.env.company,
                date=fields.Date.today()
                )
                rec.unit_amount = amount
            else:
                rec.unit_amount = rec.product_id.standard_price

class EmployeeAdvanceExpense(models.Model):
    _inherit = 'employee.advance.expense'
    _description = "Employee Advance Expense"

    total_amount_expense = fields.Float(digits=(16, 2))

    state = fields.Selection(selection=[
                        ('draft', 'Draft'),
                        ('confirm', 'Confirmed'),
                        ('first_check', 'First Checked'),
                        ('check', 'Checked'),
                        ('first_approve', 'First Approved'),
                        ('approved_hr_manager', 'Approved'),
                        ('paid', 'Done'),
                        ('done', 'Paid'),
                        ('cancel', 'Cancelled'),
                        ('reject', 'Rejected'),
                        ('payable', 'Payable'),
                        ('partial', 'Partial'),
                        ('cleared', 'Cleared')
                        ],string='State',
                        default='draft',
                        readonly=False,
                        tracking=True)
    advance_expense_clearance_line_ids = fields.One2many('advance.expense.clearance.line', 'advance_id', string='Advance Expenses Lines', copy=False)

    journal_id = fields.Many2one(
        'account.journal',
        string='Payment Method',
        compute='_compute_journal_id',
        readonly=True,
    )
    cls_journal_id = fields.Many2one('account.journal', string='Clearance Journal')
    account_clearance_date = fields.Date(string='Final Clearance Date',
                        readonly=True, copy=False)
    clearnce_account_by_id = fields.Many2one('res.users', string='Make Clearance By', readonly=True, copy=False)
    cash_cleared_amount = fields.Float(string='Cash Clearance Amount', digits='Account')
    adv_exp_type = fields.Selection([('advance', 'Advance'), ('expense', 'Expense')])
    exp_journal_id = fields.Many2one('account.journal', string='Expense Journal')
    settlement_date = fields.Date(string='Settlement Date',
                        readonly=True, copy=False)
    settlement_account_by_id = fields.Many2one('res.users', string='Make Settlement By', readonly=True, copy=False)
    settlement_move_id = fields.Many2one('account.move', string="Settlement Entry", readonly=True, copy=False)
    state_adv = fields.Selection(related='state', string="Advance State", tracking=False)
    state_exp = fields.Selection(related='state', string="Expense State", tracking=False)
    cash_clearance_date = fields.Date(string="Cash Clearance Date", copy=False)
    hr_done_date = fields.Date(string='Done Date', readonly=True, copy=False)

    x_studio_attachment = fields.Binary(string="Attachment", attachment=True)
    x_studio_attachment2 = fields.Binary(string="Attachment 2", attachment=True)
    x_studio_attachment3 = fields.Binary(string="Attachment 3", attachment=True)
    x_studio_attachment_4 = fields.Binary(string="Attachment 4", attachment=True)
    x_studio_attachment_5 = fields.Binary(string="Attachment 5", attachment=True)
    is_asset = fields.Boolean(string="Is Asset(?)", default=False)
    x_studio_to_approve = fields.Many2one('res.users', string='To Approve')
    x_studio_field_b6lRX = fields.Many2one(related='x_studio_to_approve', string='To Approve')
    x_studio_anticipated_account_code = fields.Many2one('product.product', string='Anticipated Account Code')
    capex_group_id = fields.Many2one('x.capex.group', string='Capex Group')
    capex_group_required = fields.Boolean(string='Capex required?', compute='_compute_capex_group_required')
    both_approval = fields.Boolean(default=False, string="Both Approval", help="It is true then user who has approval accounts can able to approve without caring the rules below 1000 and above 1000.")
    p_type = fields.Selection([
        ('inventory','Inventory'),
        ('consumable','Consumable'),
        ('service','Service')],string='Type')
    checker_id = fields.Many2one('res.users', string='Checker')
    first_checker_id = fields.Many2one('res.users', string='First Checker')
    first_approver_id = fields.Many2one('res.users', string='First Approver')
    checked_date = fields.Date(string='Checked Date', \
                        readonly=True, copy=False)
    created_by_director = fields.Boolean("Created by Director", default=False)
    coo_final_approver = fields.Boolean(string='COO-Final Approver', default=False)
    salary_advance = fields.Boolean(string='Is Salary Advance')

    @api.depends('currency_id')
    def _compute_journal_id(self):
        param = self.env['ir.config_parameter'].sudo().get_param(
            'isy.advance_default_journal_ids', '88')
        journal_ids = [int(j) for j in param.split(',') if j.strip().isdigit()]
        journals = self.env['account.journal'].browse(journal_ids).exists()

        for rec in self:
            rec.journal_id = journals.filtered(
                lambda j: (j.currency_id or j.company_id.currency_id) == rec.currency_id
                and (not rec.company_id or j.company_id == rec.company_id)
            )[:1]

    @api.depends('move_id', 'move_id.amount_total')
    def _compute_payed_amount(self):
        for rec in self:
            rec.paid_amount = rec.currency_id._convert(
                from_amount=rec.move_id.amount_total,
                to_currency=rec.company_id.currency_id,
                company=rec.company_id,
                date=fields.Date.today()
            )

    @api.depends('adv_exp_type', 'x_studio_anticipated_account_code', 'advance_expense_line_ids.product_id')
    def _compute_capex_group_required(self):
        for rec in self:
            if rec.adv_exp_type == 'advance':
                products = rec.x_studio_anticipated_account_code
            else:
                products = rec.advance_expense_line_ids.product_id
            required = False
            for product in products:
                account = product.property_account_expense_id or product.categ_id.property_account_expense_categ_id
                if account and account.workinprocess:
                    required = True
                    break
            rec.capex_group_required = required

    def get_apprv_hr_manager(self):
        director_id = int(self.env['ir.config_parameter'].sudo().get_param('isy.director', 241))
        if self.env.user.id != director_id and not self.env.user.has_group('base.group_system') and\
            ((self.coo_final_approver and self.env.user.id != self.first_approver_id.id) or not self.coo_final_approver):
            raise UserError(_('You do not have permission to approve this request.'))

        self.hr_validate_date = time.strftime('%Y-%m-%d')
        self.hr_manager_by_id = self.env.user.id

        if self.adv_exp_type == 'advance':
            self.state = 'paid'
            self.hr_done_date = time.strftime('%Y-%m-%d')
        else:
            self.state = 'approved_hr_manager'
        self._generate_name()

    # Done State key is 'paid'.
    # override reverse process with get_done and action_sheet_move_advance
    # no journal entry when click done
    def action_sheet_move_advance(self):
        self.write({
            'state': 'paid',
            'hr_done_date': time.strftime('%Y-%m-%d'),
        })
        if self.adv_exp_type!='advance':
            self.get_done()

    def budget_account_dict(self, account_id, price_subtotal, budget_account_dict, account_analytic,product_id=False,date_from=False,date_to=False):
        if self.currency_id and self.company_id and self.currency_id != self.company_id.currency_id:
            currency_id = self.currency_id
            rate = currency_id.with_context(date=self.request_date)
            price_subtotal = currency_id._convert(price_subtotal, self.company_id.currency_id, self.company_id, self.request_date or fields.Date.today())

        #check other PO amount
        domain = [('product_id.property_account_expense_id','=',account_id.id),('order_id.state','!=','cancel'),('order_id.invoice_count','=',0),('company_id','=',self.company_id.id)]
        if self.capex_group_id:
            domain += [('order_id.capex_group_id','=',self.capex_group_id.id)]
        po_lines = self.env['purchase.order.line'].sudo().search(domain)
        for line in po_lines:
            subtotal = line.price_subtotal
            if line.order_id.currency_id and line.order_id.company_id and line.order_id.currency_id != line.order_id.company_id.currency_id:
                currency_id = line.order_id.currency_id
                rate = currency_id.with_context(date=line.order_id.date_order)
                subtotal = currency_id._convert(subtotal, line.order_id.company_id.currency_id, line.order_id.company_id, line.order_id.date_order or fields.Date.today())
            _logger.debug('####################################################### Other PO amount')
            _logger.debug('%s, %s, %s'%(line.order_id.id,line.order_id.name,subtotal))
            price_subtotal += subtotal

        #check other Advance amount
        domain = [('x_studio_anticipated_account_code.property_account_expense_id','=',account_id.id),('id','!=',self.id),('state','not in',('cancel','reject','cleared')),('company_id','=',self.company_id.id)]
        if self.capex_group_id:
            domain += [('capex_group_id','=',self.capex_group_id.id)]
        lines = self.env['employee.advance.expense'].sudo().search(domain)
        for line in lines:
            subtotal = line.total_amount_expense
            if line.currency_id and line.company_id and line.currency_id != line.company_id.currency_id:
                currency_id = line.currency_id
                rate = currency_id.with_context(date=line.request_date)
                subtotal = currency_id._convert(subtotal, line.company_id.currency_id, line.company_id, line.request_date or fields.Date.today())
            _logger.debug('####################################################### Other Advance amount')
            _logger.debug('%s, %s, %s'%(line.id,line.name,subtotal))
            price_subtotal += subtotal

        #check other Reimbursement amount
        domain = [('product_id.property_account_expense_id','=',account_id.id),('advance_line_id.id','!=',self.id),('advance_line_id.state','not in',('cancel','reject','cleared')),('advance_line_id.company_id','=',self.company_id.id)]

        if self.capex_group_id:
            domain += [('advance_line_id.capex_group_id','=',self.capex_group_id.id)]
        lines = self.env['advance.expense.line'].sudo().search(domain)
        for line in lines:
            subtotal = line.total_amount
            if line.advance_line_id.currency_id and line.advance_line_id.company_id and line.advance_line_id.currency_id != line.advance_line_id.company_id.currency_id:
                currency_id = line.advance_line_id.currency_id
                rate = currency_id.with_context(date=line.advance_line_id.request_date)
                subtotal = currency_id._convert(subtotal, line.advance_line_id.company_id.currency_id, line.advance_line_id.company_id, line.advance_line_id.request_date or fields.Date.today())
            _logger.debug('####################################################### Other Reimbursement amount')
            _logger.debug('%s, %s, %s'%(line.advance_line_id.id,line.advance_line_id.name,subtotal))
            price_subtotal += subtotal

        #check pending Invoice
        domain = [('account_id.code','=',account_id.code),('move_id.state','=','draft'),('date','>=',date_from),('date','<=',date_to)]
        if self.capex_group_id:
            domain += [('capex_group_id','=',self.capex_group_id.id)]
        aml_lines = self.env['account.move.line'].sudo().search(domain)
        for line in aml_lines:
            subtotal = line.debit-line.credit
            _logger.debug('####################################################### Other Invoice amount')
            _logger.debug('%s, %s, %s'%(line.move_id.id,line.move_id.name,subtotal))
            price_subtotal += subtotal
        
        if account_id.id in account_analytic:
            budget_account_dict[account_id.id].append(price_subtotal)
        else:
            account_analytic.append(account_id.id)
            budget_account_dict[account_id.id] = [price_subtotal]
        return {'budget_account_dict': budget_account_dict,
                'account_analytic': account_analytic,
                'account_id': account_id}

    def accouting_budget_warning(self, order, order_line, warning_msg, budget_account_dict, account_analytic, update=False):
        for line in order_line:
            if order.adv_exp_type == 'advance':
                product_id = order.x_studio_anticipated_account_code
            else:
                product_id = line.product_id
            date_planned = order.request_date
            price_subtotal = order.total_amount_expense
            account_id = False
            asset = False
            if product_id.property_account_expense_id:
                account_id = product_id.property_account_expense_id
            elif product_id.categ_id.property_account_expense_categ_id:
                account_id = product_id.categ_id.property_account_expense_categ_id

            if account_id:
                if not account_id.no_budget:
                    if account_id.workinprocess and not order.capex_group_id:
                        raise UserError('You will need to put Capex Group for this account code.')
                    elif not account_id.workinprocess and order.capex_group_id:
                        raise UserError('You will not need to add Capex Group for this account code. Please remove Capex Group.')
                    
                    domain = [('start_date', '<=', date_planned), ('end_date', '>=', date_planned),
                    ('state', '=', 2), ('account_id.code', '=', account_id.code)] # including ISYA
                    budget_id = self.env['budgetextension.budget'].sudo().search(domain)
                    if budget_id:
                        practical_amount = sum(budget_id.mapped('practical_amount')) or 0
                        planned_amount = sum(budget_id.mapped('planned_amount')) or 0
                        vals = order.budget_account_dict(account_id, price_subtotal, budget_account_dict, account_analytic,product_id=product_id.id,date_from=budget_id[0].start_date,date_to=budget_id[0].end_date)
                        total_price = (sum(budget_account_dict.get(account_id.id)))
                        if (practical_amount + total_price) > planned_amount:
                            warning_msg.append('\"The budget limit for account code (%s) is exceeded. \n Please contact the Director or COO\". \n' % product_id.name)
                    else: # asset/capex budget
                        if order.capex_group_id:
                            group_name = order.capex_group_id.name
                        else:
                            group_name = self.env['x.capex.group'].sudo().search([('account_ids','in',account_id.id)],limit=1).name
                        domain = [('x_start_date', '<=', date_planned), ('x_end_date', '>=', date_planned),('x_name', '=', group_name)]
                        budget_id = self.env['x_capex'].sudo().search(domain)
                        if budget_id:
                            budget_amount = budget_id.sudo().x_budget_total_total*-1
                            actual_amount = budget_id.sudo().x_total_total*-1
                            vals = order.budget_account_dict(account_id, price_subtotal, budget_account_dict, account_analytic,product_id=product_id.id,date_from=budget_id[0].x_start_date,date_to=budget_id[0].x_end_date)
                            total_price = (sum(budget_account_dict.get(account_id.id)))
                            if (actual_amount + total_price) > budget_amount:
                                warning_msg.append('\"The budget limit for account code (%s) is exceeded. \n Please contact the Director or COO\". \n' % product_id.name)                    
                        elif account_id.code.startswith("5") or account_id.name.startswith("5"):
                            raise UserError("Please contact Odoo team to choose the correct account code.\n %s doesn't have the current fiscal year budget"%(product_id.display_name))
            else:
                raise UserError("%s is not an expense type. \n Please contact Odoo team to choose the correct account code."%(product_id.display_name))
        if warning_msg:
            raise UserError(_(''.join(warning_msg)))

    #Special case for PD, Chinthe Fund & Sustainable Account
    def check_special_accounts(self):
        avoid_rules_accounts = self.env['ir.config_parameter'].sudo().get_param(
            'mt_isy.avoid_rules_accounts', [])
        if self.adv_exp_type == 'advance':
            if str(self.x_studio_anticipated_account_code.name) in avoid_rules_accounts.split(",") or\
                str(self.x_studio_anticipated_account_code.default_code) in avoid_rules_accounts.split(","):
                return True
        else:
            for line in self.advance_expense_line_ids:
                if str(line.product_id.name) in avoid_rules_accounts.split(",") or\
                    str(line.product_id.default_code) in avoid_rules_accounts.split(","):
                    return True

        return False

    def to_bool(self, value):
        if value:
            return str(value).strip().lower() in ['true', '1', 'yes']

        return False

    #Check if the amount is less than the allowed amount only need first approve
    def check_coo_final_approver(self):
        if self.adv_exp_type == 'expense' or self.salary_advance:
            return False

        amount_check = float(self.env['ir.config_parameter'].sudo().get_param(
            'isy.adv_reim_amount_check', 0.00))
        if amount_check > 0:
            converted_amount = self.currency_id._convert(self.total_amount_expense, self.company_id.currency_id, self.company_id, self.request_date or fields.Date.today())
            if converted_amount < amount_check:
                return True

        return False

    def check_two_step_approver(self):
        return self.to_bool(self.env['ir.config_parameter'].sudo().get_param(
            'isy.adv_reim_two_step_approve', False))

    def check_two_step_check(self):
        return self.to_bool(self.env['ir.config_parameter'].sudo().get_param(
            'isy.adv_reim_two_step_check', False))

    def check_coo_approve_special_account(self):
        return self.to_bool(self.env['ir.config_parameter'].sudo().get_param(
            'isy.adv_reim_coo_approve_special_account', False))

    def check_approval_steps(self):
        director_id = int(self.env['ir.config_parameter'].sudo().get_param('isy.director', 241))
        coo_id = int(self.env['ir.config_parameter'].sudo().get_param('isy.COO', 1811))
        bm_assistant_id = int(self.env['ir.config_parameter'].sudo().get_param('isy.bm_assistant', 1795))
        bm_id = int(self.env['ir.config_parameter'].sudo().get_param('isy.bm', 178))
        self.first_approver_id = coo_id
        self.first_checker_id = bm_assistant_id
        self.checker_id = bm_id
        if self.created_by_director:
            self.x_studio_to_approve = director_id
            self.x_studio_field_b6lRX = director_id
            self.first_approver_id = False
            self.first_checker_id = False
            self.checker_id = False
        else:
            if self.x_studio_to_approve.id in (coo_id, director_id) or (self.check_special_accounts()):
                #Checker will become CCM for COO & Director
                self.x_studio_to_approve = bm_assistant_id
                self.x_studio_field_b6lRX = bm_assistant_id
                self.first_checker_id = False
                if not self.check_two_step_check():
                    self.x_studio_to_approve = bm_id
                    self.x_studio_field_b6lRX = bm_id
                    self.checker_id = False

            if self.x_studio_to_approve.id == bm_id:
                self.first_checker_id = False
                self.checker_id = False

            if not self.check_two_step_check():
                self.first_checker_id = False
            if not self.check_two_step_approver() or (self.check_special_accounts() and not self.check_coo_approve_special_account()): #Special case for PD, Chinthe Fund & Sustainable
                self.first_approver_id = False

    @api.model_create_multi
    def create(self, vals_list):
        gty_comp = self.env['res.company'].sudo().search([('name','ilike','GTY')])
        if len(self.env.companies)>1 or self.env.companies[0].id!=gty_comp.id:
            raise UserError(_("Please change your current company to '"+(gty_comp.name or '')+"'"))

        director_id = int(self.env['ir.config_parameter'].sudo().get_param('isy.director', 241))
        for values in vals_list:
            values['created_by_director'] = self.env.user.id == director_id

        advance_expenses = super().create(vals_list)
        for rec in advance_expenses:
            if rec.total_amount_expense <= 0:
                raise UserError("Your requested amount cannot be ZERO. \nPlease input Unit Price and Quantity.")
            rec.check_approval_steps()
            warning_msg = []
            budget_account_dict = {}
            account_analytic = []
            rec.accouting_budget_warning(rec, rec.advance_expense_line_ids, warning_msg, budget_account_dict, account_analytic, update=False)
        return advance_expenses

    def _get_director_mail(self):
        return self.env['ir.config_parameter'].sudo().get_param('isy.director_email', 'director@isyedu.org')

    def write(self, values):
        if self.state != 'draft' and values and 'x_studio_anticipated_account_code' in values.keys() and self.env.user.login not in (self._get_director_mail(),'odooadmin@isyedu.org'):
            raise UserError("You cannot change Anticipated Account Code on this state. Please contact to Administrator.")
        if self.state != 'draft' and values and values.get('advance_expense_line_ids') and len(values['advance_expense_line_ids'][0] or [])>2 \
                and 'product_id' in values['advance_expense_line_ids'][0][2].keys() and self.env.user.login not in (self._get_director_mail(),'odooadmin@isyedu.org'):
            raise UserError("You cannot change Anticipated Account Code on this state. Please contact to Administrator.")
        res = super(EmployeeAdvanceExpense, self).write(values)
        for rec in self:
            if rec.total_amount_expense<=0:
                raise UserError("Your requested amount cannot be ZERO. \nPlease input Unit Price and Quantity.")
            warning_msg = []
            budget_account_dict = {}
            account_analytic = []
            if 'advance_expense_line_ids' in values:  
                    rec.accouting_budget_warning(rec, rec.advance_expense_line_ids, warning_msg, budget_account_dict, account_analytic, update=True)
        return res

    def _generate_name(self):
        if self.name == 'New' or self.name == False:
            if self.adv_exp_type == 'advance':
                self.name = self.env['ir.sequence'].next_by_code('employee.advance.expense')
            else:
                self.name = self.env['ir.sequence'].next_by_code('employee.advance.expense.reimbursement')

    @api.constrains('advance_expense_line_ids')
    def check_lines_count(self):
        if len(self.advance_expense_line_ids) > 1:
            raise ValidationError(_("Advance Expense Line only allow to add one line."))

    @api.onchange('partner_id')
    def onchange_partner_id(self):
        if self.partner_id and self.adv_exp_type == 'advance':
            self.account_id = self.partner_id.property_account_receivable_id.id
        else:
            self.account_id = self.partner_id.property_account_payable_id.id

    @api.model
    def _reminder_for_clearance(self):
        for rec in self.search([('state', '=', 'done'), ('salary_advance', '=', False), ('adv_exp_type', '=', 'advance')]):
            no_of_days = abs((fields.Date.today() - rec.account_validate_date).days)
            if no_of_days > 30:
                template = self.env.ref('mt_isy.clearance_reminder')
                self.env['mail.template'].browse(template.id).send_mail(rec.id)

    def days_between(d1, d2):
        return abs((d2 - d1).days)

    def make_settlement(self):
        vals = {
            'amount': self.total_amount_expense,
            'currency_id': self.currency_id.id
        }
        res_id = self.env['expense.settlement'].create(vals)
        wizard_form = self.env.ref('mt_isy.view_isy_expense_settlement', False)

        return {
                    'name': 'Settlement',
                    'type': 'ir.actions.act_window',
                    'view_mode': 'form',
                    'view_mode': 'form',
                    'res_model': 'expense.settlement',
                    'res_id': res_id.id,
                    'views': [(wizard_form.id, 'form')],
                    'target': 'new',
                    'domain': [],
                    'context': {}
        }

    def get_done(self):
        self._generate_name()
        if self.adv_exp_type == 'advance':
            if self.env.user.has_group('account.group_account_manager'):
                if self.journal_id.type == 'cash':
                    raise UserError(_('You can not make this payment!'))
            state = 'done'
        else:
            state = 'payable'
        if not self.move_id:
            if self.currency_id.id != self.env.company.currency_id.id:
                today_rate = self.env['res.currency.rate'].search([('currency_id', '=', self.currency_id.id), ('name', '=', str(fields.Date.today()))])
                if not today_rate:
                    raise ValidationError(_("There has no currecy rate for today."))

            created_moves = self.env['account.move']
            prec = self.env['decimal.precision'].precision_get('Account')
            if not self.journal_id:
                raise UserError(_("No Credit account found for the Journal, please configure one.") % (self.journal_id))
            if not self.journal_id:
                raise UserError(_("No Debit account found for the account, please configure one.") % (self.account_id))
            for line in self:
                adv_exp_date = fields.Date.context_today(self)
                if line.company_id != self.env.company:
                    raise UserError(_("You are doing from different company."))
                company_currency = line.company_id.currency_id
                current_currency = line.currency_id
                amount = current_currency._convert(
                    from_amount=line.total_amount_expense,
                    to_currency=company_currency,
                    company=self.env.company,
                    date=adv_exp_date
                )
                _logger.info(f"Converted Amount: {amount}, Original: {line.total_amount_expense}, Currency: {current_currency.name}")

                ref = line.name
                prec = company_currency.rounding  # Use correct currency rounding
                ref = line.name
                if self.adv_exp_type == 'advance':
                    move_line_credit = {
                        'name': ref,
                        'account_id': line.journal_id.default_account_id.id,
                        'debit': 0.0,
                        'credit': amount,
                        'journal_id': line.journal_id.id,
                        'partner_id': line.partner_id.id,
                        'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
                        'amount_currency': line.total_amount_expense * -1.0,
                    }
                    move_line_debit = {
                        'name': ref,
                        'account_id': line.account_id.id,
                        'credit': 0.0,
                        'debit': amount,
                        'journal_id': line.journal_id.id,
                        'partner_id': line.partner_id.id,
                        'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
                        'amount_currency': line.total_amount_expense,
                    }
                    move_vals = {
                        'ref': line.name,
                        'date': adv_exp_date or False,
                        'journal_id': line.journal_id.id,
                        'narration': line.reason_for_advance,
                        'line_ids': [(0, 0, move_line_debit), (0, 0, move_line_credit)],
                    }
                else:
                    move_line_list = []
                    move_line_credit = (0, 0, {
                        'name': ref,
                        'account_id': line.account_id.id,
                        'debit': 0.0,
                        'credit': amount,
                        'journal_id': line.exp_journal_id.id,
                        'partner_id': line.partner_id.id,
                        'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
                        'amount_currency': line.total_amount_expense * -1.0,
                    })
                    move_line_list.append(move_line_credit)
                    for adv_exp_line in line.advance_expense_line_ids:
                        debit_amount = current_currency._convert(
                            from_amount=adv_exp_line.total_amount,
                            to_currency=company_currency,
                            company=self.env.company,
                            date=adv_exp_date
                        )
                        move_line_debit = (0, 0, {
                            'name': ref,
                            'account_id': adv_exp_line.product_id.property_account_expense_id.id,
                            'credit': 0.0,
                            'debit': debit_amount,
                            'journal_id': line.exp_journal_id.id,
                            'partner_id': line.partner_id.id,
                            'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
                            'amount_currency': line.total_amount_expense,
                            'capex_group_id': self.capex_group_id.id
                        })
                        move_line_list.append(move_line_debit)
                    move_vals = {
                        'ref': line.name,
                        'date': adv_exp_date or False,
                        'journal_id': line.exp_journal_id.id,
                        'narration': line.reason_for_advance,
                        'line_ids': move_line_list,
                    }
                _logger.info(f"Creating journal entry with values: {move_vals}")
                move = self.env['account.move'].create(move_vals)

                line.write({'move_id': move.id,
                            'state': state,
                            'account_validate_date': time.strftime('%Y-%m-%d'),
                            'account_by_id': line.env.user.id,
                            'is_paid': True})
                created_moves |= move
            return [x.id for x in created_moves]

        #Journal Entry exists for old data and update state, hr_done_date, account_validate_date
        else:
            for line in self:
                line.write({'state': state,
                            'hr_done_date': line.account_validate_date,
                            'account_validate_date': time.strftime('%Y-%m-%d'),
                            })
                if line.move_id.state == 'draft':
                    line.move_id.write({
                        'date': time.strftime('%Y-%m-%d'),
                    })

    def get_first_check(self):
        self._generate_name()
        if (self.first_checker_id and self.first_checker_id.id!=self.env.user.id):
            if self.env.user.login!='odooadmin@isyedu.org':
                raise UserError("%s is reviewer for this request. You are not allowed to check this."%(self.first_checker_id.name))

        self.state = 'first_check'

    def get_check(self):
        self._generate_name()
        if (self.checker_id and self.checker_id.id!=self.env.user.id):
            if self.env.user.login!='odooadmin@isyedu.org':
                raise UserError("%s is reviewer for this request. You are not allowed to check this."%(self.checker_id.name))

        self.state = 'check'
        self.checked_date = time.strftime('%Y-%m-%d')

    def get_first_approval(self):
        self._generate_name()
        if (self.first_approver_id and self.first_approver_id.id!=self.env.user.id):
            if self.env.user.login not in ('odooadmin@isyedu.org', self._get_director_mail()):
                raise UserError("%s is reviewer for this request. You are not allowed to approve this."%(self.first_approver_id.name))

        self.state = 'first_approve'

    def get_confirm(self):
        _logger.info("Confirming advance expense.....")
        _logger.info(f"Expense Type: {self.adv_exp_type}")
        if not self.advance_expense_line_ids:
            raise UserError(_('Please add some advance expense lines.'))

        if self.x_studio_to_approve and self.x_studio_to_approve.id!=self.env.user.id:
            if self.env.user.login!='odooadmin@isyedu.org':
                raise UserError("%s is approver for this request. You are not allowed to approve this."%(self.x_studio_to_approve.name))
        if self.adv_exp_type == 'advance':
            if len(self.advance_expense_line_ids) > 1:
                raise ValidationError(_("Advance only allow to add one record for Advance Expense Lines."))
            check_misc = self.advance_expense_line_ids.filtered(lambda x: x.product_id.x_studio_misc == False)
            if len(check_misc) > 0:
                raise ValidationError(_("Please choose Product for Advance Only!"))
        if self.adv_exp_type == 'expense' and len(self.advance_expense_line_ids) > 1:
            raise ValidationError(_("Reimbursement only allow to add one record for Advance Expense Lines."))
        total_amount = self.total_amount_expense

        _logger.info(f"Advance/Reimbursement Number: {self.name}")

        if self.currency_id and self.company_id and self.currency_id != self.company_id.currency_id:
            currency_id = self.currency_id
            rate = currency_id.with_context(date=self.request_date)
            total_amount = currency_id._convert(self.total_amount_expense, self.company_id.currency_id, self.company_id, self.request_date or fields.Date.today())

        #If amount is less than allowed amount, then go to final approver to COO
        self.coo_final_approver = False if self.check_special_accounts() else self.check_coo_final_approver()

        self.state = 'confirm'
        self.confirm_date = time.strftime('%Y-%m-%d')
        self.confirm_by_id = self.env.user.id
        self._generate_name()

    # Done State key is 'paid'.
    # override reverse process with get_done and action_sheet_move_advance
    # no journal entry when click done
    def action_sheet_move_advance(self):
        self.write({
            'state': 'paid',
            'hr_done_date': time.strftime('%Y-%m-%d'),
        })
        if self.adv_exp_type!='advance':
            self.get_done()

    def make_clearance(self):
        if not self.cash_cleared_amount and not self.advance_expense_clearance_line_ids and self.salary_advance:
            raise UserError(_("Salary Advance Clearance will make clearance from payslip!"))
        if not self.advance_expense_clearance_line_ids:
            raise ValidationError(_("Please fill clearance lines."))
        #amount that is for bank and local control but can be different exchange rate.
        clear_amount = sum(result.total_amount for result in self.advance_expense_clearance_line_ids.search([('cls_move_id', '=', False), ('advance_id', '=', self.id)]))
        if not self.cash_cleared_amount and round(clear_amount, 2) != self.total_amount_expense:
            raise ValidationError(_("Please fill Cash Clearance Amount"))
        if not self.salary_advance:
            if round(clear_amount + self.cash_cleared_amount, 2) != self.total_amount_expense:
                raise ValidationError(_("Clearance lines total amount and cash clearance amount are different."))
            move_vals = self.get_normal_move_vals(clear_amount)
        else:
            move_vals = self.get_salary_adv_move_vals(clear_amount)

        move = self.env['account.move'].create(move_vals)
        clearance_total_amount = sum(result.total_amount for result in self.advance_expense_clearance_line_ids.search([('advance_id', '=', self.id)]))
        state = 'partial' if self.total_amount_expense != round(clearance_total_amount + self.cash_cleared_amount, 2) else 'cleared'
        self.write({
                    'state': state,
                    'account_clearance_date': '' if state != 'cleared' else time.strftime('%Y-%m-%d'),
                    'clearnce_account_by_id': self.env.user.id,
                    })
        self.advance_expense_clearance_line_ids.search([('cls_move_id', '=', False), ('advance_id', '=', self.id)]).write({'cls_move_id': move.id})

    def get_salary_adv_move_vals(self, clear_amount):
        created_moves = self.env['account.move']
        prec = self.env['decimal.precision'].precision_get('Account')
        if not self.advance_expense_clearance_line_ids:
            raise UserError(_("Please add advance clearance line"))

        vals = []
        adv_cls_date = self.cash_clearance_date or fields.Date.context_today(self)
        company_currency = self.company_id.currency_id
        current_currency = self.currency_id

        #usd amount
        amount = current_currency.with_context({'date': self.account_validate_date}).compute(clear_amount, company_currency)

        ref = self.name
        move_line_credit = (0, 0, {
            'name': ref,
            'account_id': self.account_id.id,
            'debit': 0.0 if float_compare(amount, 0.0, precision_digits=prec) > 0 else -amount,
            'credit': amount if float_compare(amount, 0.0, precision_digits=prec) > 0 else 0.0,
            'journal_id': self.cls_journal_id.id,
            'partner_id': self.partner_id.id,
            'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
            'amount_currency': clear_amount * -1.0,
        })
        vals.append(move_line_credit)

        #convert mmk to usd
        cash_debit_amount = current_currency.with_context({'date': self.cash_clearance_date}).compute(clear_amount, company_currency)
        cash_move_line_debit = (0, 0, {
            'name': ref,
            'account_id': self.journal_id.default_account_id.id,
            'credit': 0.0 if float_compare(cash_debit_amount, 0.0, precision_digits=prec) > 0 else -cash_debit_amount,
            'debit': cash_debit_amount if float_compare(cash_debit_amount, 0.0, precision_digits=prec) > 0 else 0.0,
            'journal_id': self.cls_journal_id.id,
            'partner_id': self.partner_id.id,
            'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
            'amount_currency': clear_amount,
        })
        vals.append(cash_move_line_debit)

        #diff amount with usd
        diff_amount = amount - cash_debit_amount

        if diff_amount != 0:
            account_id = self.company_id.currency_exchange_journal_id.default_account_id.id
            #convert usd to mmk
            diff_amount_currency = company_currency.with_context({'date': self.cash_clearance_date}).compute(diff_amount, current_currency)
            gain_loss_diff = (0, 0, {
                'name': ref,
                'account_id': account_id,
                'credit': 0.0 if float_compare(diff_amount, 0.0, precision_digits=prec) > 0 else -diff_amount,
                'debit': diff_amount if float_compare(diff_amount, 0.0, precision_digits=prec) > 0 else 0.0,
                'journal_id': self.cls_journal_id.id,
                'partner_id': self.partner_id.id,
                'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
                'amount_currency': diff_amount_currency,
            })
            vals.append(gain_loss_diff)

        move_vals = {
            'ref': str(self.name) + "[Salary Advance Clearance]",
            'date': adv_cls_date or False,
            'journal_id': self.cls_journal_id.id,
            'narration': self.reason_for_advance,
            'line_ids': vals,
        }
        return move_vals

    def get_normal_move_vals(self, clear_amount):
        created_moves = self.env['account.move']
        prec = self.env['decimal.precision'].precision_get('Account')
        if not self.journal_id:
            raise UserError(_("No Credit account found for the Journal, please configure one.") % (self.journal_id))
        if not self.journal_id:
            raise UserError(_("No Debit account found for the account, please configure one.") % (self.account_id))
        if not self.advance_expense_clearance_line_ids:
            raise UserError(_("Please add advance clearance line"))

        vals = []
        adv_cls_date = self.cash_clearance_date or fields.Date.context_today(self)
        company_currency = self.company_id.currency_id
        current_currency = self.currency_id
        #usd amount
        amount = current_currency._convert(
            from_amount=self.total_amount_expense,
            to_currency=company_currency,
            company=self.env.company,
            date=self.account_validate_date
        )
        ref = self.name
        move_line_credit = (0, 0, {
            'name': ref,
            'account_id': self.account_id.id,
            'debit': 0.0 if float_compare(amount, 0.0, precision_digits=prec) > 0 else -amount,
            'credit': amount if float_compare(amount, 0.0, precision_digits=prec) > 0 else 0.0,
            'journal_id': self.cls_journal_id.id,
            'partner_id': self.partner_id.id,
            #                 'analytic_account_id': category_id.account_analytic_id.id if category_id.type == 'sale' else False,
            'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
            # 'amount_currency': company_currency != current_currency and - 1.0 * self.total_amount_expense or 0.0,
            'amount_currency': self.total_amount_expense * -1.0,
        })
        vals.append(move_line_credit)

        counter_amount = 0
        counter_amount_currency = 0
        for line in self.advance_expense_clearance_line_ids:
            #usd amount
            line_amount = current_currency._convert(
                from_amount=line.total_amount,
                to_currency=company_currency,
                company=self.env.company,
                date=self.cash_clearance_date
            )
            #mmk amount
            counter_amount_currency += line.total_amount
            #usd amount
            counter_amount += line_amount
            move_line_debit = (0, 0, {
                'name': ref,
                'account_id': line.product_id.property_account_expense_id.id or line.product_id.categ_id.property_account_expense_categ_id.id or False,
                'credit': 0.0 if float_compare(line_amount, 0.0, precision_digits=prec) > 0 else -line_amount,
                'debit': line_amount if float_compare(line_amount, 0.0, precision_digits=prec) > 0 else 0.0,
                'journal_id': line.advance_id.cls_journal_id.id,
                'partner_id': line.advance_id.partner_id.id,
                'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
                'amount_currency': line.total_amount,
                'capex_group_id': self.capex_group_id.id,
            })
            vals.append(move_line_debit)

        cash_debit_amount = 0
        if self.total_amount_expense > counter_amount_currency:
            #mmk amount
            cash_debit_amount_before = self.cash_cleared_amount  # self.total_amount_expense - counter_amount_currency
            #convert mmk to usd
            cash_debit_amount = current_currency._convert(
                from_amount=cash_debit_amount_before,
                to_currency=company_currency,
                company=self.env.company,
                date=self.cash_clearance_date
            )
            cash_move_line_debit = (0, 0, {
                'name': ref,
                'account_id': self.journal_id.default_account_id.id,
                'credit': 0.0 if float_compare(cash_debit_amount, 0.0, precision_digits=prec) > 0 else -cash_debit_amount,
                'debit': cash_debit_amount if float_compare(cash_debit_amount, 0.0, precision_digits=prec) > 0 else 0.0,
                'journal_id': self.cls_journal_id.id,
                'partner_id': self.partner_id.id,
                'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
                'amount_currency': cash_debit_amount_before,
            })
            vals.append(cash_move_line_debit)
        #diff amount with usd
        diff_amount = round(amount, 2) - round(cash_debit_amount + counter_amount, 2)

        if diff_amount:
            account_id = self.company_id.currency_exchange_journal_id.default_account_id.id
            #convert usd to mmk
            diff_amount_currency = company_currency._convert(
                from_amount=diff_amount,
                to_currency=current_currency,
                company=self.env.company,
                date=self.cash_clearance_date
            )
            gain_loss_diff = (0, 0, {
                'name': ref,
                'account_id': account_id,
                'credit': 0.0 if float_compare(diff_amount, 0.0, precision_digits=prec) > 0 else -diff_amount,
                'debit': diff_amount if float_compare(diff_amount, 0.0, precision_digits=prec) > 0 else 0.0,
                'journal_id': self.cls_journal_id.id,
                'partner_id': self.partner_id.id,
                'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
                'amount_currency': diff_amount_currency,
            })
            vals.append(gain_loss_diff)

        move_vals = {
            'ref': str(self.name) + "[Clearance]",
            'date': adv_cls_date or False,
            'journal_id': self.cls_journal_id.id,
            'narration': self.reason_for_advance,
            'line_ids': vals,
        }
        return move_vals


class ProductProduct(models.Model):
    _inherit = 'product.product'

    x_studio_misc = fields.Boolean(related='product_tmpl_id.x_studio_misc', string='Misc')


class AdvanceExpenseLine(models.Model):
    _inherit = "advance.expense.line"

    adv_exp_type = fields.Selection(
        [('advance', 'Advance'), ('expense', 'Expense')],
        related='advance_line_id.adv_exp_type',
    )
    practical_amount = fields.Float(compute='_compute_practical_amount', string='Practical Amount')
    planned_amount = fields.Float(compute='_compute_planned_amount', string='Planned Amount')
    amount_difference = fields.Float(compute='_compute_difference', string='Remaining Balance')
    company_currency_id = fields.Many2one(
        'res.currency',
        string='Company Currency',
        default=lambda self: self.env.company.currency_id.id,
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get('adv_exp_type') == 'expense':
            res['product_id'] = False
        return res

    def _budget_product(self):
        self.ensure_one()
        advance = self.advance_line_id
        if advance.adv_exp_type == 'advance' and 'x_studio_anticipated_account_code' in advance._fields:
            return advance.x_studio_anticipated_account_code
        return self.product_id

    def _expense_account(self, product):
        if not product:
            return self.env['account.account']
        if product.property_account_expense_id:
            return product.property_account_expense_id
        return product.categ_id.property_account_expense_categ_id

    def _capex_group_name(self, account):
        advance = self.advance_line_id
        if 'capex_group_id' in advance._fields and advance.capex_group_id:
            return advance.capex_group_id.name
        group = self.env['x.capex.group'].sudo().search([('account_ids', 'in', account.id)], limit=1)
        return group.name

    def _budget_amounts(self):
        self.ensure_one()
        planned = practical = 0.0
        product = self._budget_product()
        account = self._expense_account(product)
        date_planned = self.advance_line_id.request_date
        if not account or not date_planned:
            return planned, practical
        budget = self.env['budgetextension.budget'].sudo().search([
            ('start_date', '<=', date_planned),
            ('end_date', '>=', date_planned),
            ('state', '=', 2),
            ('account_id', '=', account.id),
        ])
        if budget:
            return sum(budget.mapped('planned_amount')), sum(budget.mapped('practical_amount'))
        capex = self.env['x_capex'].sudo().search([
            ('x_start_date', '<=', date_planned),
            ('x_end_date', '>=', date_planned),
            ('x_name', '=', self._capex_group_name(account)),
        ], limit=1)
        if capex:
            return capex.x_budget_total_total * -1, capex.x_total_total * -1
        return planned, practical

    @api.depends('product_id', 'advance_line_id', 'advance_line_id.adv_exp_type', 'advance_line_id.request_date')
    def _compute_planned_amount(self):
        for line in self:
            planned, _practical = line._budget_amounts()
            line.planned_amount = planned

    @api.depends('product_id', 'advance_line_id', 'advance_line_id.adv_exp_type', 'advance_line_id.request_date')
    def _compute_practical_amount(self):
        for line in self:
            _planned, practical = line._budget_amounts()
            line.practical_amount = practical

    @api.depends('planned_amount', 'practical_amount')
    def _compute_difference(self):
        for line in self:
            line.amount_difference = line.planned_amount - line.practical_amount
