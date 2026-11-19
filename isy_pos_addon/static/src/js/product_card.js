/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { formatCurrency } from "@web/core/currency";
import { ProductCard } from "@point_of_sale/app/components/product_card/product_card";
import { usePos } from "@point_of_sale/app/hooks/pos_hook";

patch(ProductCard.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
    },

    get productPrice() {
        if (this.props.isComboPopup || !this.pos.config.show_product_price) {
            return "";
        }
        const product = this.props.product;
        if (!product) {
            return "";
        }
        const order = this.pos.getOrder();
        const pricelist = order?.pricelist_id || this.pos.config.pricelist_id;
        const fiscalPosition = order?.fiscal_position_id;
        const template = product.product_tmpl_id || product;
        const variant = product.product_tmpl_id ? product : product.product_variant_ids?.[0];
        const opts = {
            overridedValues: { pricelist, fiscalPosition },
        };
        const taxDetails = template.combo_ids?.length
            ? template.getComboTaxDetails(opts)
            : (variant || template).getTaxDetails(opts);
        if (!taxDetails) {
            return "";
        }
        const amount =
            this.pos.config.iface_tax_included === "total"
                ? taxDetails.total_included
                : taxDetails.total_excluded;
        return formatCurrency(amount, this.pos.config.currency_id.id);
    },
});
