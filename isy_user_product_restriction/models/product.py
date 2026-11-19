# rom odoo import api, models
# from odoo.osv import expression
# import logging

# _logger = logging.getLogger(__name__)


# # ---------- helpers ----------

# def _restriction_domain_for_user(env, *, on_variant=False):
#     """
#     Build the restriction domain from the current user's Allowed Products.

#     - BOTH lists filled  -> AND (intersection)
#     - ONLY products      -> filter by products
#     - none               -> no extra filter

#     Uses sudo() and a context flag to avoid recursive calls to our own _search.
#     """
#     # Use a context flag so any comodel lookups we trigger won't call our own _search.
#     total_prod = []
#     prod_id = None
#     safe_env = env(context=dict(env.context, upr_skip=True))
#     u = safe_env.user.sudo()
#         # Read ids safely (no recursion because of upr_skip)
#     prod_ids = u.user_product_ids.ids or []

#     if not prod_ids:
#         return []

#     return [('product_tmpl_id', 'in', prod_ids) if on_variant else ('id', 'in', prod_ids)]


# def _apply_user_restriction(env, args, *, on_variant=False):
#     """Intersect incoming args with the user restriction domain (if any)."""
#     extra = _restriction_domain_for_user(env, on_variant=on_variant)
#     return expression.AND([args, extra]) if extra else args


# # ---------- product.template ----------

# class ProductTemplate(models.Model):
#     _inherit = 'product.template'

#     @api.model
#     def _search(self, args, offset=0, limit=None, order=None, count=False,
#                 access_rights_uid=None, **kwargs):
#         # Skip restriction when we're fetching the allowed lists (to avoid recursion)
#         if self.env.context.get('upr_skip'):
#             # Call parent with the minimal positional signature (args, offset, limit, order)
#             return super()._search(args, offset, limit, order)

#         # Apply your user restriction (AND/OR depending on lists)
#         args = _apply_user_restriction(self.env, args, on_variant=False)
#         # Call parent with minimal positional signature
#         return super()._search(args, offset, limit, order)


# class ProductProduct(models.Model):
#     _inherit = 'product.product'

#     @api.model
#     def _search(self, args, offset=0, limit=None, order=None, count=False,
#                 access_rights_uid=None, **kwargs):
#         if self.env.context.get('upr_skip'):
#             return super()._search(args, offset, limit, order)

#         args = _apply_user_restriction(self.env, args, on_variant=True)
#         return super()._search(args, offset, limit, order)
