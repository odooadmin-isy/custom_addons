import logging

from odoo import models

_logger = logging.getLogger(__name__)


class ResUsers(models.Model):
    _inherit = 'res.users'

    def write(self, vals):
        old_groups_by_user = {}
        if 'group_ids' in vals:
            old_groups_by_user = {user.id: user.group_ids for user in self}

        result = super().write(vals)

        if old_groups_by_user:
            for user in self:
                user._notify_group_change(old_groups_by_user.get(user.id))
        return result

    def _notify_group_change(self, old_groups):
        """Email administrators when this user's explicit groups change."""
        self.ensure_one()
        old_groups = old_groups or self.env['res.groups']
        added = self.group_ids - old_groups
        removed = old_groups - self.group_ids
        if not added and not removed:
            return

        group_changes = self._format_group_changes(added, removed)
        template = self.env.ref(
            'notify_group_change.notify_group_change_template',
            raise_if_not_found=False,
        )
        if not template:
            _logger.warning(
                'Mail template notify_group_change.notify_group_change_template is missing'
            )
            return

        try:
            template.sudo().with_context(
                group_changes=group_changes,
                changed_by=self.env.user.partner_id.name,
            ).send_mail(self.id)
        except Exception:
            _logger.exception(
                'Failed to send group change notification for user %s',
                self.login,
            )

    def _format_group_changes(self, added, removed):
        """Build FROM/TO lines, pairing groups that share a privilege."""
        changes = []
        paired = self.env['res.groups']
        privileges = (added | removed).mapped('privilege_id')
        for privilege in privileges:
            old_in_privilege = removed.filtered(lambda group: group.privilege_id == privilege)
            new_in_privilege = added.filtered(lambda group: group.privilege_id == privilege)
            paired |= old_in_privilege | new_in_privilege
            old_name = ', '.join(old_in_privilege.mapped('full_name')) or 'None'
            new_name = ', '.join(new_in_privilege.mapped('full_name')) or 'None'
            changes.append('FROM: %s To: %s' % (old_name, new_name))

        for group in removed - paired:
            changes.append('FROM: %s To: None' % group.full_name)
        for group in added - paired:
            changes.append('FROM: None To: %s' % group.full_name)
        return changes
