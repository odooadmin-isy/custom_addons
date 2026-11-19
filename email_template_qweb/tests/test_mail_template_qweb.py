# Copyright 2016 Therp BV <http://therp.nl>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.tests.common import TransactionCase


class TestMailTemplateQweb(TransactionCase):
    def test_email_template_qweb(self):
        template = self.env.ref('email_template_qweb.email_template_demo1')
        mail_values = template._generate_template([self.env.user.id], ['body_html'])
        self.assertIn(
            '<footer>',
            mail_values[self.env.user.id]['body_html'],
            'Did not receive rendered template in response. Got: \n%s\n'
            % mail_values[self.env.user.id]['body_html'],
        )
        mail_values = template.generate_email(self.env.user.id, ['body_html'])
        self.assertIn(
            '<footer>',
            mail_values['body_html'],
            'Did not receive rendered template in response. Got: \n%s\n'
            % mail_values['body_html'],
        )
