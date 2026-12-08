from datetime import datetime

from odoo import fields, models


class AccountReport(models.Model):
    _inherit = 'account.report'

    def _get_pdf_export_html(self, options, lines, additional_context=None, template=None):
        additional_context = dict(additional_context or {})
        date_to = (options.get('date') or {}).get('date_to')
        additional_context.setdefault(
            'date_filter',
            datetime.strptime(date_to, '%Y-%m-%d').strftime('%B %Y') if date_to else None,
        )
        additional_context.setdefault(
            'printed_on',
            fields.Datetime.now().strftime('%Y-%m-%d %H:%M'),
        )
        additional_context.setdefault('company_name', self.env.company.name)
        additional_context.setdefault('currency_symbol', self.env.company.currency_id.symbol)
        return super()._get_pdf_export_html(
            options,
            lines,
            additional_context=additional_context,
            template=template,
        )


class AccountCashFlowReportHandler(models.AbstractModel):
    _inherit = 'account.cash.flow.report.handler'

    def _custom_options_initializer(self, report, options, previous_options):
        # The standard handler keeps only bank, cash, and general journals.
        # A custom statement that pulls profit from the Profit and Loss report
        # must keep every journal, including sales and purchase. Otherwise the
        # profit line cannot match the Profit and Loss or the Balance Sheet.
        if report.line_ids:
            return
        super()._custom_options_initializer(report, options, previous_options=previous_options)

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        # The standard handler always inserts its own layout (opening cash,
        # advance payments, unclassified activities, closing cash, and the
        # bank accounts). A report that already has its own lines should show
        # that format only.
        if report.line_ids:
            return []
        return super()._dynamic_lines_generator(
            report, options, all_column_groups_expression_totals, warnings=warnings
        )
