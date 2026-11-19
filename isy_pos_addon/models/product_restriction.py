# -*- coding: utf-8 -*-
"""Skip paid user_product_restriction _search so archived products can be read.

The paid module uses a v17 _search signature and does not forward
active_test=False. Fetching an archived template (or its variant) then
raises AccessError with an empty ir.rule list.
"""

from odoo import api, models
from odoo.fields import Domain


_SKIP_SEARCH_MODULES = (
    'odoo.addons.user_product_restriction',
    'odoo.addons.isy_user_product_restriction',
    'odoo.addons.isy_pos_addon',
)


def _user_is_unrestricted(env):
    if env.su or env.context.get('upr_skip'):
        return True
    user = env.user
    if getattr(env, 'is_superuser', lambda: False)():
        return True
    if hasattr(user, '_is_superuser') and user._is_superuser():
        return True
    try:
        if user.has_group('base.group_system'):
            return True
        if not user.has_group('user_product_restriction.group_restrict_product'):
            return True
    except Exception:
        return True
    return False


def _restriction_domain(env, *, on_variant=False):
    if _user_is_unrestricted(env):
        return []

    user = env.user.sudo().with_context(upr_skip=True, active_test=False)
    product_ids = user.user_product_ids.ids
    category_ids = user.user_category_ids.ids
    if not product_ids and not category_ids:
        return []

    product_field = 'product_tmpl_id' if on_variant else 'id'
    domain = []
    if product_ids:
        domain.append((product_field, 'in', product_ids))
    if category_ids:
        domain.append(('categ_id', 'in', category_ids))
    return domain


def _search_skipping_paid(recordset, domain, offset, limit, order, active_test, bypass_access):
    """Call the next _search after the paid/ISY restriction wrappers."""
    for cls in type(recordset).mro():
        module = getattr(cls, '__module__', '') or ''
        if cls.__name__ in ('ProductTemplate', 'ProductProduct') and any(
            module.startswith(prefix) or module.endswith(prefix)
            for prefix in _SKIP_SEARCH_MODULES
        ):
            continue
        func = cls.__dict__.get('_search')
        if func:
            return func(
                recordset, domain, offset=offset, limit=limit, order=order,
                active_test=active_test, bypass_access=bypass_access,
            )
    return models.Model._search(
        recordset, domain, offset=offset, limit=limit, order=order,
        active_test=active_test, bypass_access=bypass_access,
    )


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    @api.model
    def _search(self, domain, offset=0, limit=None, order=None, *, active_test=True, bypass_access=False):
        if not bypass_access and active_test:
            extra = _restriction_domain(self.env, on_variant=False)
            if extra:
                domain = Domain.AND([domain, extra])
        return _search_skipping_paid(
            self, domain, offset, limit, order, active_test, bypass_access,
        )


class ProductProduct(models.Model):
    _inherit = 'product.product'

    @api.model
    def _search(self, domain, offset=0, limit=None, order=None, *, active_test=True, bypass_access=False):
        if not bypass_access and active_test:
            extra = _restriction_domain(self.env, on_variant=True)
            if extra:
                domain = Domain.AND([domain, extra])
        return _search_skipping_paid(
            self, domain, offset, limit, order, active_test, bypass_access,
        )
