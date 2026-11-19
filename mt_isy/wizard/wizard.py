# -*- coding: utf-8 -*-
import time
from odoo import api, fields, models, tools, _
import datetime
from odoo.exceptions import ValidationError,UserError
from odoo.tools import float_compare, float_is_zero
import logging
_logger = logging.getLogger(__name__)

def posted_move_balance(env, domain):
    grouped = env['account.move.line'].sudo()._read_group(domain, aggregates=['debit:sum', 'credit:sum'])
    if not grouped:
        return 0.0
    debit, credit = grouped[0]
    return (debit or 0.0) - (credit or 0.0)

def posted_move_amount(env, domain, use_default_rate, currency_rate, company_currency_id, asset_journal_id=81):
    """Same result as the CASE sum.

    1. Other currency, and not the default rate -> amount_currency / rate
    2. Fixed asset account on journal 81 -> debit
    3. Everything else -> debit - credit
    """
    Line = env['account.move.line'].sudo()
    company_currency = ['|', ('currency_id', '=', False), ('currency_id', '=', company_currency_id)]

    foreign_domain = []
    if not use_default_rate:
        foreign_domain = domain + [
            ('currency_id', '!=', False),
            ('currency_id', '!=', company_currency_id),
        ]

    asset_domain = domain + [
        ('account_id.account_type', '=', 'asset_fixed'),
        ('journal_id', '=', asset_journal_id),
    ]
    if foreign_domain:
        asset_domain += company_currency

    rest_domain = domain + [
        '!', '&',
        ('account_id.account_type', '=', 'asset_fixed'),
        ('journal_id', '=', asset_journal_id),
    ]
    if foreign_domain:
        rest_domain += company_currency

    total = posted_move_balance(env, rest_domain)

    grouped = Line._read_group(asset_domain, aggregates=['debit:sum'])
    total += (grouped[0][0] or 0.0) if grouped else 0.0

    if foreign_domain:
        grouped = Line._read_group(foreign_domain, aggregates=['amount_currency:sum'])
        total += (grouped[0][0] or 0.0) / currency_rate
    return total


def sql_account_code(env, alias='acc'):
    """Odoo 19 dropped account_account.code; codes live in company-keyed JSON."""
    root_id = int(env.company.root_id.id)
    return (
        f"COALESCE({alias}.code_store->>'{root_id}', "
        f"(SELECT value FROM jsonb_each_text({alias}.code_store) LIMIT 1))"
    )


class BudgetDisplayCostManagerWizard(models.TransientModel):
    _name = 'budget.display.cost.manager.wizard'
    _description = 'Budget Display Cost Manager Wizard'

    def _posted_balance(self, domain):
        grouped = self.env['account.move.line'].sudo()._read_group(domain, aggregates=['debit:sum', 'credit:sum'])
        if not grouped:
            return 0.0
        debit, credit = grouped[0]
        return (debit or 0.0) - (credit or 0.0)


    @api.model
    def default_get(self,fields):
        res = super(BudgetDisplayCostManagerWizard, self).default_get(fields)
        result = self.env['budget.display.cost.manager.result'].search([('create_uid','=',self.env.user.id)])
        if result:
            result.unlink()
        return res

    def _get_current_fiscal_year(self):
        current_date = datetime.datetime.now().date()
        afy = self.env['account.fiscal.year'].search([('date_from','<=',str(current_date)),('date_to','>=',str(current_date))])[0]
        return afy.id

    def _get_group_budget_ccm_user(self):
        group_id = self.env.ref('capex_opex_report.group_budget_ccm_user').id
        user_ids = self.get_users_from_group(group_id)
        return [('id','in',user_ids)]

    def get_users_from_group(self,group_id):
        users_ids = []
        sql_query = """select uid from res_groups_users_rel where gid = %s"""                
        params = (group_id,)
        self.env.cr.execute(sql_query, params)
        results = self.env.cr.fetchall()
        for users_id in results:
            users_ids.append(users_id[0])
        return users_ids

    name = fields.Many2one('account.fiscal.year', string="Fiscal Year", default=_get_current_fiscal_year)
    user_id = fields.Many2one('res.users', string="Users", domain=_get_group_budget_ccm_user)
    use_default_rate = fields.Boolean(string="Use Default Rate", default=True)
    currency_rate = fields.Float(string="Currency Rate", default=2100)

    def generate_budget_list(self):
        vals = []
        
        result = self.env['budget.display.cost.manager.result'].search([('create_uid','=',self.env.user.id)])
        if result:
            result.unlink()

        if not self.user_id:
            user_id = self.env.user
        else:
            user_id = self.user_id
        
        date_start = self.name.date_from
        date_end  = self.name.date_to

        product_ids = self.env['product.product'].search([('product_tmpl_id','in',user_id.user_product_ids.ids)])
        account_ids = product_ids.sudo().mapped('property_account_expense_id').filtered(lambda x: x.code.startswith('5'))
        if user_id.has_group('capex_opex_report.group_budget_cosolidated_user'):
            account_ids += self.env['account.account'].sudo().search([('code','=like','5%'),('id','not in',account_ids.ids),('company_ids','in',[4,1])])
            # GALA account requested by SL
            account_ids += self.env['account.account'].sudo().search([('code','=','451006'),('company_ids','in',[4,1])])
            _logger.debug(account_ids)

        if not account_ids:
            raise ValidationError(_("No records found."))

        account_code_sql = sql_account_code(self.env)
        currency_rate = 2100
        if not self.use_default_rate:
            currency_rate = self.currency_rate
            exclude_acc_codes = [x.strip() for x in self.env['ir.config_parameter'].sudo().get_param('isy.exclude_acc_code_for_opex_desire_rate', '').split(',')]
            for acc_id in self.env['account.account'].sudo().search([('code', 'in', exclude_acc_codes)]):
                account_ids -= acc_id

        query = """
            SELECT
                account_code,
                ARRAY_AGG(account_name) AS account_name,
                SUM(planned_amount) AS planned_amount,
                SUM(practical_amount) AS practical_amount,
                SUM(practical_amount_currency) AS practical_amount_currency
            FROM (
                SELECT
                    {account_code} AS account_code,
                    acc.name AS account_name,
                    planned_amount AS planned_amount,
                    0 AS practical_amount,
                    0 AS practical_amount_currency
                FROM budgetextension_budget b
                LEFT JOIN account_account acc ON acc.id = b.account_id
                WHERE acc.id IN %s
                AND start_date >= %s
                AND b.end_date <= %s

                UNION ALL

                SELECT
                    {account_code} AS account_code,
                    acc.name AS account_name,
                    0 AS planned_amount,
                    (debit - credit) AS practical_amount,
                    CASE
                        WHEN aml.currency_id != comp.currency_id
                        THEN aml.amount_currency / %s
                        ELSE (debit - credit)
                    END AS practical_amount_currency
                FROM account_move_line aml
                LEFT JOIN account_move am
                    ON am.id = aml.move_id
                LEFT JOIN account_account acc
                    ON acc.id = aml.account_id
                LEFT JOIN res_company comp
                    ON comp.id = aml.company_id
                WHERE acc.id IN %s
                AND am.state = 'posted'
                AND aml.date >= %s
                AND aml.date <= %s
            ) A
            GROUP BY account_code
            ORDER BY account_code;
        """.format(account_code=account_code_sql)

        params = (
            tuple(account_ids.ids), # planned account codes
            date_start,             # planned start date
            date_end,               # planned end date
            currency_rate,          # currency conversion
            tuple(account_ids.ids), # practical account codes
            date_start,             # practical start date
            date_end,               # practical end date
        )

        self.env.cr.execute(query, params)
        results = self.env.cr.dictfetchall()
        for res in results:
            account_code = res.get('account_code')
            account_names = res.get('account_name')
            if isinstance(account_names, list) and account_names:
                account_name = account_names[0]  # Take the first dictionary
            if isinstance(account_name, dict):
                    account_name = account_name.get('en_US') or list(account_name.values())[0]  # Extract name
            else:
                account_name = ""

            planned_amount = res.get('planned_amount')
            practical_amount = res.get('practical_amount')
            practical_amount_currency = res.get('practical_amount_currency')
            if planned_amount!=0 or practical_amount!=0:
                vals.append({
                    "name": f"[{account_code}]-{account_name}",
                    "user_id": user_id.id,
                    "budget": planned_amount,
                    "actual": practical_amount if self.use_default_rate else practical_amount_currency,
                    "remaining": planned_amount - practical_amount,
                })
        _logger.debug("end listing.")

        if vals:
            self.env['budget.display.cost.manager.result'].create(vals)
            wizard_form = self.env.ref('mt_isy.view_isy_budget_display_result', False)

            return {
                        'name': 'Budget',
                        'type': 'ir.actions.act_window',
                        'view_mode': 'list',
                        'res_model': 'budget.display.cost.manager.result',
                        'views': [(wizard_form.id, 'list')],            
                        'target': 'current',
                        'domain' : [('create_uid','=', self.env.user.id)],
                    }
        else:
            raise ValidationError(_("No records found."))


class BudgetDisplayCostManagerResult(models.TransientModel):
    _name = 'budget.display.cost.manager.result'
    _description = 'Budget Display Cost Manager Result'

    name = fields.Char(string = 'Account')
    user_id = fields.Many2one('res.users',string='User')
    budget = fields.Float(string = 'Budget')
    actual = fields.Float(string = 'YTD')
    remaining = fields.Float(string='Remaining')
    group_id = fields.Many2one('budgetextension.grouping', string='Group')
    budget_id = fields.Many2one('budgetextension.budget',string='Extended Budget')


class BudgetDisplayConsolidatedWizard(models.TransientModel):
    _name = 'budget.display.consolidated.wizard'
    _description = 'Budget Display Consolidated Wizard'

    @api.model
    def default_get(self,fields):
        res = super(BudgetDisplayConsolidatedWizard, self).default_get(fields)
        result = self.env['budget.display.consolidated.result'].search([('create_uid','=',self.env.user.id)])
        if result:
            result.unlink()
        return res

    def _get_current_fiscal_year(self):
        current_date = datetime.datetime.now().date()
        afy = self.env['account.fiscal.year'].search([('date_from','<=',str(current_date)),('date_to','>=',str(current_date))])[0]
        return afy.id

    def get_users_from_group(self,group_id):
        users_ids = []
        sql_query = """select uid from res_groups_users_rel where gid = %s"""                
        params = (group_id,)
        self.env.cr.execute(sql_query, params)
        results = self.env.cr.fetchall()
        for users_id in results:
            users_ids.append(users_id[0])
        return users_ids

    def _get_group_budget_ccm_user(self):
        group_id = self.env.ref('capex_opex_report.group_budget_ccm_user').id
        user_ids = self.get_users_from_group(group_id)
        return [('id','in',user_ids)]

    name = fields.Many2one('account.fiscal.year', string="Fiscal Year", default=_get_current_fiscal_year)
    user_id = fields.Many2one('res.users', string="Users", domain=_get_group_budget_ccm_user)
    use_default_rate = fields.Boolean(string="Use Default Rate", default=True)
    currency_rate = fields.Float(string="Currency Rate", default=2100)

    def generate_budget_list(self):
        vals = []
        _logger.debug("start deleting.")
        result = self.env['budget.display.consolidated.result'].search([('create_uid','=',self.env.user.id)])
        if result:
            result.unlink()
        _logger.debug("end deleting.")

        _logger.debug("start searching.")
        date_start = self.name.date_from
        date_end  = self.name.date_to

        if not self.user_id:
            user_id = self.env.user
        else:
            user_id = self.user_id
        product_ids = self.env['product.product'].search([('product_tmpl_id','in',user_id.user_product_ids.ids)])
        account_ids = product_ids.sudo().mapped('property_account_expense_id').filtered(lambda x: x.code.startswith('5'))
        # if self.env.user.id==2:
        if user_id.has_group('capex_opex_report.group_budget_cosolidated_user'):
            account_ids += self.env['account.account'].sudo().search([('code','=like','5%'),('id','not in',account_ids.ids),('company_ids','in',[4,1])])
            # GALA account requested by SL
            account_ids += self.env['account.account'].sudo().search([('code','=','451006'),('company_ids','in',[4,1])])
            _logger.debug(account_ids)

        if not account_ids:
            raise ValidationError(_("No records found."))
        account_code_sql = sql_account_code(self.env)

        currency_rate = 2100
        if not self.use_default_rate:
            currency_rate = self.currency_rate
            exclude_acc_codes = [x.strip() for x in self.env['ir.config_parameter'].sudo().
                                get_param('isy.exclude_acc_code_for_opex_desire_rate', '').split(',')]
            for acc_id in self.env['account.account'].sudo().search([('code', 'in', exclude_acc_codes)]):
                account_ids -= acc_id

        query = """
            SELECT
                account_code,
                ARRAY_AGG(account_name) AS account_name,
                SUM(planned_amount) AS planned_amount,
                SUM(planned_amount_100) AS planned_amount_100,
                SUM(practical_amount) AS practical_amount,
                SUM(practical_amount_currency) AS practical_amount_currency
            FROM (
                SELECT
                    {account_code} AS account_code,
                    acc.name AS account_name,
                    planned_amount AS planned_amount,
                    planned_amount AS planned_amount_100,
                    0 AS practical_amount,
                    0 AS practical_amount_currency
                FROM budgetextension_budget b
                LEFT JOIN account_account acc ON acc.id = b.account_id
                WHERE acc.id IN %s
                AND start_date >= %s
                AND b.end_date <= %s

                UNION ALL

                SELECT
                    {account_code} AS account_code,
                    acc.name AS account_name,
                    0 AS planned_amount,
                    0 AS planned_amount_100,
                    (debit - credit) AS practical_amount,
                    CASE
                        WHEN aml.currency_id != comp.currency_id
                        THEN aml.amount_currency / %s
                        ELSE (debit - credit)
                    END AS practical_amount_currency
                FROM account_move_line aml
                LEFT JOIN account_move am
                    ON am.id = aml.move_id
                LEFT JOIN account_account acc
                    ON acc.id = aml.account_id
                LEFT JOIN res_company comp
                    ON comp.id = aml.company_id
                WHERE acc.id IN %s
                AND am.state = 'posted'
                AND aml.date >= %s
                AND aml.date <= %s
            ) A
            GROUP BY account_code
            ORDER BY account_code;
        """.format(account_code=account_code_sql)

        params = (
            tuple(account_ids.ids), # planned account codes
            date_start,             # planned start date
            date_end,               # planned end date
            currency_rate,          # currency conversion
            tuple(account_ids.ids), # practical account codes
            date_start,             # practical start date
            date_end,               # practical end date
        )
        self.env.cr.execute(query, params)
        results = self.env.cr.dictfetchall()

        for res in results:
            account_code = res.get('account_code')
            account_names = res.get('account_name')
            if isinstance(account_names, list) and account_names:
                account_name = account_names[0]  # Take the first dictionary
            if isinstance(account_name, dict):
                    account_name = account_name.get('en_US') or list(account_name.values())[0]  # Extract name
            else:
                account_name = "" 
            planned_amount = res.get('planned_amount')
            planned_amount_100 = res.get('planned_amount_100')
            practical_amount = res.get('practical_amount')
            practical_amount_currency = res.get('practical_amount_currency')
            if planned_amount!=0 or practical_amount!=0:
                vals.append({
                    "name": f"[{str(account_code)}]-{account_name}",
                    "user_id": user_id.id,
                    "budget_100": planned_amount_100,
                    "budget": planned_amount,
                    "actual": practical_amount if self.use_default_rate else practical_amount_currency,
                    "remaining_100": planned_amount_100 - (practical_amount if self.use_default_rate else practical_amount_currency),
                    "remaining": planned_amount - (practical_amount if self.use_default_rate else practical_amount_currency),
                })
        _logger.debug("end listing.")

        if vals:
            _logger.debug("start creating.")
            self.env['budget.display.consolidated.result'].create(vals)
            _logger.debug("end creating.")
            wizard_form = self.env.ref('mt_isy.view_isy_budget_display_consolidated_result', False)
            
            return {
                        'name': 'Budget',
                        'type': 'ir.actions.act_window',
                        'view_mode': 'list',
                        'res_model': 'budget.display.consolidated.result',
                        'views': [(wizard_form.id, 'list')],            
                        'target': 'current',
                        'domain' : [('create_uid','=', self.env.user.id)],
                    }
        else:
            raise ValidationError(_("No records found."))


class BudgetDisplayConsolidatedResult(models.TransientModel):
    _name = 'budget.display.consolidated.result'
    _description = 'Budget Display Consolidated Result'

    name = fields.Char(string = 'Account')
    user_id = fields.Many2one('res.users',string='User')
    budget_100 = fields.Float(string = 'Budget (100%)')
    budget = fields.Float(string = 'Budget (85%)')
    actual = fields.Float(string = 'YTD')
    remaining = fields.Float(string='Remaining (85%)')
    remaining_100 = fields.Float(string='Remaining (100%)')
    group_id = fields.Many2one('budgetextension.grouping', string='Group')
    budget_id = fields.Many2one('budgetextension.budget',string='Extended Budget')


class BudgetDisplayCCMWizardCapex(models.TransientModel):
    _name = 'budget.display.ccm.wizard.capex'
    _description = 'Budget Display CCM Wizard Capex'

    @api.model
    def default_get(self,fields):
        res = super(BudgetDisplayCCMWizardCapex, self).default_get(fields)
        result = self.env['budget.display.ccm.result.capex'].search([('create_uid','=',self.env.user.id)])
        if result:
            result.unlink()
        return res

    def _get_current_fiscal_year(self):
        current_date = datetime.datetime.now().date()
        afy = self.env['account.fiscal.year'].search([('date_from','<=',str(current_date)),('date_to','>=',str(current_date))])[0]
        return afy.id

    def get_users_from_group(self,group_id):
        users_ids = []
        sql_query = """select uid from res_groups_users_rel where gid = %s"""                
        params = (group_id,)
        self.env.cr.execute(sql_query, params)
        results = self.env.cr.fetchall()
        for users_id in results:
            users_ids.append(users_id[0])
        return users_ids

    def _get_group_budget_ccm_user(self):
        group_id = self.env.ref('capex_opex_report.group_budget_ccm_user_capex').id
        user_ids = self.get_users_from_group(group_id)
        return [('id','in',user_ids)]

    name = fields.Many2one('account.fiscal.year', string="Fiscal Year", default=_get_current_fiscal_year)
    user_id = fields.Many2one('res.users', string="Users", domain=_get_group_budget_ccm_user)
    use_default_rate = fields.Boolean(string="Use Default Rate", default=True)
    currency_rate = fields.Float(string="Currency Rate", default=2100)

    def generate_budget_list(self):
        vals = []
        _logger.debug("start deleting.")
        result = self.env['budget.display.ccm.result.capex'].search([('create_uid','=',self.env.user.id)])
        if result:
            result.unlink()
        _logger.debug("end deleting.")
        if self.user_id:
            user_id = self.user_id
        else:
            user_id = self.env.user

        _logger.debug("start searching.")
        date_start = self.name.date_from
        date_end  = self.name.date_to

        group_id = self.env.ref('capex_opex_report.group_budget_cosolidated_user').id
        conso_user_ids = self.sudo().get_users_from_group(group_id)

        domain = [('from_date', '>=', date_start), ('to_date', '<=', date_end),('type_id.name','ilike','expense')]
        all_budget_ids = self.env['capital.budget.template'].sudo().search(domain)
        _logger.debug("start listing.")
        for budget_id in all_budget_ids:
            #if b_acc.id in account_ids.ids:
            planned_amount = 0
            planned_amount = budget_id.planned_amount
            budget_group_id = self.env['x.capex.group'].sudo().search([('name','=',budget_id.name)])
            if user_id.id not in conso_user_ids and user_id.id not in budget_group_id.user_ids.ids:
                continue
            sequence = budget_group_id.sequence
            budget_accounts = budget_group_id.account_ids
            wip_accounts = self.env['account.account'].sudo().search([('workinprocess','=',True)])
                
            practical_amount = 0
            line_obj = self.env['account.move.line'].sudo()
            domain = [('date','>=',date_start),('date','<=',date_end),('move_id.state','=','posted'),
                    ('account_id', 'in', wip_accounts.ids),('capex_group_id.name','=',budget_id.name)]
            practical_amount = posted_move_amount(
                                    self.env,
                                    domain,
                                    self.use_default_rate,
                                    self.currency_rate or 2100.0,
                                    self.env.company.currency_id.id,
                                )


            if planned_amount!=0 or practical_amount!=0:
                res = {
                        "name": budget_id.name,
                        "budget": planned_amount,
                        "actual": practical_amount,
                        "remaining": planned_amount - practical_amount,
                        "budget_id": budget_id.id,
                        "sequence": sequence,
                    }
                vals.append(res)

        _logger.debug("end listing.")
        if vals:
            _logger.debug("start creating.")
            self.env['budget.display.ccm.result.capex'].create(vals)
            _logger.debug("end creating.")
            wizard_form = self.env.ref('mt_isy.view_isy_budget_display_ccm_result_capex', False)
            
            return {
                        'name': 'Budget',
                        'type': 'ir.actions.act_window',
                        'view_mode': 'list',
                        'res_model': 'budget.display.ccm.result.capex',
                        'views': [(wizard_form.id, 'list')],            
                        'target': 'current',
                        'domain' : [('create_uid','=', self.env.user.id)],
                    }
        else:
            raise ValidationError(_("No records found."))


class BudgetDisplayCCMResultCapex(models.TransientModel):
    _name = 'budget.display.ccm.result.capex'
    _description = 'Budget Display CCM Result Capex'
    _order = 'sequence'

    name = fields.Char(string = 'Account')
    budget = fields.Float(string = 'Budget')
    actual = fields.Float(string = 'YTD')
    remaining = fields.Float(string='Remaining')
    budget_id = fields.Many2one('capital.budget.template',string='Capital Budget')
    sequence = fields.Integer('Sequence',default=1)


class BudgetDisplayConsolidatedWizardCapex(models.TransientModel):
    _name = 'budget.display.consolidated.wizard.capex'
    _description = 'Budget Display Consolidated Wizard Capex'

    @api.model
    def default_get(self,fields):
        res = super(BudgetDisplayConsolidatedWizardCapex, self).default_get(fields)
        result = self.env['budget.display.consolidated.result.capex'].search([('create_uid','=',self.env.user.id)])
        if result:
            result.unlink()
        return res

    def _get_current_fiscal_year(self):
        current_date = datetime.datetime.now().date()
        afy = self.env['account.fiscal.year'].search([('date_from','<=',str(current_date)),('date_to','>=',str(current_date))])[0]
        return afy.id

    def get_users_from_group(self,group_id):
        users_ids = []
        sql_query = """select uid from res_groups_users_rel where gid = %s"""                
        params = (group_id,)
        self.env.cr.execute(sql_query, params)
        results = self.env.cr.fetchall()
        for users_id in results:
            users_ids.append(users_id[0])
        return users_ids

    def _get_group_budget_ccm_user(self):
        group_id = self.env.ref('capex_opex_report.group_budget_ccm_user').id
        user_ids = self.get_users_from_group(group_id)
        return [('id','in',user_ids)]

    name = fields.Many2one('account.fiscal.year', string="Fiscal Year", default=_get_current_fiscal_year)
    user_id = fields.Many2one('res.users', string="Users", domain=_get_group_budget_ccm_user)
    use_default_rate = fields.Boolean(string="Use Default Rate", default=True)
    currency_rate = fields.Float(string="Currency Rate", default=2100)

    def generate_budget_list(self):
        vals = []
        _logger.debug("start deleting.")
        result = self.env['budget.display.consolidated.result.capex'].search([('create_uid','=',self.env.user.id)])
        if result:
            result.unlink()
        _logger.debug("end deleting.")
        if self.user_id:
            user_id = self.user_id
        else:
            user_id = self.env.user

        _logger.debug("start searching.")
        date_start = self.name.date_from
        date_end  = self.name.date_to
        group_id = self.env.ref('capex_opex_report.group_budget_cosolidated_user').id
        conso_user_ids = self.sudo().get_users_from_group(group_id)

        domain = [('from_date', '>=', date_start), ('to_date', '<=', date_end),('type_id.name','ilike','expense')]
        all_budget_ids = self.env['capital.budget.template'].search(domain)
        _logger.debug("start listing.")
        budget_date_filter = self.env['ir.config_parameter'].sudo().get_param('isy.consolidated_capex_budget_date_filter', '2026-07-01')
        for budget_id in all_budget_ids:
            planned_amount = 0
            planned_amount = budget_id.planned_amount
            planned_amount_100 = budget_id.planned_amount_100
            budget_group_id = self.env['x.capex.group'].search([('name','=',budget_id.name)])
            if user_id.id not in conso_user_ids and user_id.id not in budget_group_id.user_ids.ids:
                continue
            sequence = budget_group_id.sequence
            budget_accounts = budget_group_id.account_ids
            wip_accounts = self.env['account.account'].sudo().search([('workinprocess','=',True)])
                
            practical_amount = 0
            line_obj = self.env['account.move.line']
            domain = ['&','&','&',('date','>=', budget_date_filter),('date','<=',date_end),('move_id.state','=','posted')
                    ,'&',('account_id', 'in', wip_accounts.ids),('capex_group_id.name','=',budget_id.name)]

            # practical_amount = posted_move_balance(self.env, domain)
            practical_amount = posted_move_amount(
                                    self.env,
                                    domain,
                                    self.use_default_rate,
                                    self.currency_rate or 2100.0,
                                    self.env.company.currency_id.id,
                                )

            if planned_amount!=0 or practical_amount!=0:
                res = {
                        "name": budget_id.name,
                        "budget": planned_amount,
                        "budget_100": planned_amount_100,
                        "actual": practical_amount,
                        "remaining": planned_amount - practical_amount,
                        "remaining_100": planned_amount_100 - practical_amount,
                        "budget_id": budget_id.id,
                        "sequence": sequence,
                    }
                vals.append(res)

        _logger.debug("end listing.")
        if vals:
            _logger.debug("start creating.")
            self.env['budget.display.consolidated.result.capex'].create(vals)
            _logger.debug("end creating.")
            wizard_form = self.env.ref('mt_isy.view_isy_budget_display_consolidated_result_capex', False)
            
            return {
                        'name': 'Budget',
                        'type': 'ir.actions.act_window',
                        'view_mode': 'list',
                        'res_model': 'budget.display.consolidated.result.capex',
                        'views': [(wizard_form.id, 'list')],            
                        'target': 'current',
                        'domain' : [('create_uid','=', self.env.user.id)],
                    }
        else:
            raise ValidationError(_("No records found."))


class BudgetDisplayConsolidatedResultCapex(models.TransientModel):
    _name = 'budget.display.consolidated.result.capex'
    _description = 'Budget Display Consolidated Result Capex'
    _order = 'sequence'

    name = fields.Char(string = 'Account')
    budget = fields.Float(string = 'Budget (85%)')
    budget_100 = fields.Float(string = 'Budget (100%)')
    actual = fields.Float(string = 'YTD')
    remaining = fields.Float(string='Remaining (85%)')
    remaining_100 = fields.Float(string='Remaining (100%)')
    budget_id = fields.Many2one('capital.budget.template',string='Capital Budget')
    sequence = fields.Integer('Sequence',default=1)


class ExpenseSettlement(models.TransientModel):
    _name = 'expense.settlement'
    _description = 'Expense Settlement'

    name = fields.Many2one('account.journal', string="Payment Method",domain=[('type','in',['cash','bank'])])
    amount = fields.Float(string="Settlement Amount")
    currency_id = fields.Many2one('res.currency', string= "Currency")

    def make_expense_settlement(self):
        if 'employee.advance.expense' not in self.env:
            raise UserError(_('Employee advance expense is not available.'))
        obj_eae = self.env['employee.advance.expense'].search([('id','=',self._context.get('active_id'))])

        move_vals = self.get_move_vals(obj_eae)
        move = self.env['account.move'].create(move_vals)
        move.action_post()
        vals = {
            'state': 'cleared',
            'settlement_move_id': move.id,
            'settlement_date': time.strftime('%Y-%m-%d'), 
            'settlement_account_by_id': self.env.user.id
        }
        obj_eae.write(vals)
        return True

    def get_move_vals(self,obj_eae):
        prec = self.env['decimal.precision'].precision_get('Account')
        if not  self.name.default_account_id:
                raise UserError(_("No Credit account found for the Journal, please configure one."))
        if not self.name.default_account_id:
                raise UserError(_("No Debit account found for the account, please configure one."))


        vals = []
        adv_cls_date = fields.Date.context_today(self)
        company_currency = obj_eae.company_id.currency_id
        current_currency = obj_eae.currency_id
        #usd amount
        amount = current_currency._convert(
            from_amount=obj_eae.total_amount_expense,
            to_currency=company_currency,
            company=self.env.company,
            date=obj_eae.account_validate_date
        )
        ref = obj_eae.name 
        move_line_debit = (0,0, {
            'name': ref,
            'account_id': obj_eae.account_id.id,
            'credit': 0.0 if float_compare(amount, 0.0, precision_digits=prec) > 0 else -amount,
            'debit': amount if float_compare(amount, 0.0, precision_digits=prec) > 0 else 0.0,
            'journal_id': self.name.id,
            'partner_id': obj_eae.partner_id.id,
            'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
            'amount_currency': 1.0 * obj_eae.total_amount_expense,
        })
        vals.append(move_line_debit)
        cash_amount = current_currency._convert(
            from_amount=obj_eae.total_amount_expense,
            to_currency=company_currency,
            company=self.env.company,
            date=obj_eae.account_validate_date
        )
        move_line_credit = (0,0, {
            'name': ref,
            'account_id': self.name.default_account_id.id,
            'debit': 0.0 if float_compare(cash_amount, 0.0, precision_digits=prec) > 0 else -cash_amount,
            'credit': cash_amount if float_compare(cash_amount, 0.0, precision_digits=prec) > 0 else 0.0,
            'journal_id': self.name.id,
            'partner_id': obj_eae.partner_id.id,
            'currency_id': current_currency.id if company_currency != current_currency else company_currency.id,
            'amount_currency': -1.0 * obj_eae.total_amount_expense,
        })
        vals.append(move_line_credit)

        #diff amount with usd
        diff_amount = cash_amount - amount
            
        if diff_amount:
            account_id = obj_eae.company_id.currency_exchange_journal_id.default_account_id.id
            #convert usd to mmk
            diff_amount_currency = company_currency.compute(diff_amount,current_currency )
            gain_loss_diff = (0,0, {
                'name': ref,
                'account_id': account_id,
                'credit': 0.0 if float_compare(diff_amount, 0.0, precision_digits=prec) > 0 else -diff_amount,
                'debit': diff_amount if float_compare(diff_amount, 0.0, precision_digits=prec) > 0 else 0.0,
                'journal_id': self.name.id,
                'partner_id': obj_eae.partner_id.id,
            })
            vals.append(gain_loss_diff)
        move_vals = {
            'ref': str(obj_eae.name) + "[Clearance]",
            'date': adv_cls_date or False,
            'journal_id': self.name.id,
            'narration':obj_eae.reason_for_advance,
            'line_ids': vals,
        }
        return move_vals

class BudgetDisplayCostManagerResultDummy(models.TransientModel):
    _name = 'budget.display.cost.manager.dummy'

    name = fields.Char(string = '#')
