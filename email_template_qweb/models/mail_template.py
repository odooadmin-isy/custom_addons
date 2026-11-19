# Copyright 2016 Therp BV <http://therp.nl>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import fields, models


class MailTemplate(models.Model):
    _inherit = 'mail.template'

    body_type = fields.Selection(
        [('qweb', 'QWeb'), ('qweb_view', 'QWeb View')],
        string='Body templating engine',
        default='qweb',
        required=True,
    )
    body_view_id = fields.Many2one(
        'ir.ui.view',
        string='QWeb View',
        domain=[('type', '=', 'qweb')],
    )
    body_view_arch = fields.Text(related='body_view_id.arch')

    def _render_field(
        self,
        field,
        res_ids,
        engine='inline_template',
        compute_lang=False,
        res_ids_lang=False,
        set_lang=False,
        add_context=None,
        options=None,
    ):
        if field != 'body_html' or self.body_type != 'qweb_view':
            return super()._render_field(
                field,
                res_ids,
                engine=engine,
                compute_lang=compute_lang,
                res_ids_lang=res_ids_lang,
                set_lang=set_lang,
                add_context=add_context,
                options=options,
            )

        self.ensure_one()
        if isinstance(res_ids, int):
            res_ids = [res_ids]
        if not self.body_view_id:
            return dict.fromkeys(res_ids, '')

        if compute_lang:
            templates_res_ids = self._classify_per_lang(res_ids)
        elif res_ids_lang:
            templates_res_ids = {}
            for res_id, lang in res_ids_lang.items():
                lang_values = templates_res_ids.setdefault(
                    lang, (self.with_context(lang=lang), [])
                )
                lang_values[1].append(res_id)
        elif set_lang:
            templates_res_ids = {set_lang: (self.with_context(lang=set_lang), res_ids)}
        else:
            templates_res_ids = {self.env.context.get('lang'): (self, res_ids)}

        render_options = dict(self._fields['body_html'].render_options or {})
        if options:
            render_options.update(options)

        results = {}
        for template, tpl_res_ids in templates_res_ids.values():
            ctx = dict(add_context or {})
            ctx.setdefault('email_template', template)
            results.update(
                template._render_template(
                    template.body_view_id.id,
                    template.render_model,
                    tpl_res_ids,
                    engine='qweb_view',
                    add_context=ctx,
                    options=render_options,
                )
            )
        return results

    def generate_email(self, res_ids, fields=None):
        """Compatibility wrapper for callers still using the v17 method name."""
        self.ensure_one()
        multi_mode = True
        if isinstance(res_ids, int):
            res_ids = [res_ids]
            multi_mode = False
        result = self._generate_template(res_ids, fields or ['body_html'])
        return result if multi_mode else result[res_ids[0]]
