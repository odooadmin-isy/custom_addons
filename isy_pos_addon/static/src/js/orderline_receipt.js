/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { Orderline } from "@point_of_sale/app/components/orderline/orderline";

patch(Orderline.prototype, {
    get lineScreenValues() {
        const vals = super.lineScreenValues;
        if (this.props.mode !== "receipt" || !this.line?.order_id || this.props.basic_receipt) {
            return vals;
        }
        const line = this.line;
        const uom = line.product_id?.uom_id?.name || "";
        const qty = Number(line.qty || 0).toFixed(2);
        // The long receipt prints the product and price on the first line,
        // and "1.00 Unit(s) x 130,000.00 K / Unit" on the next.
        vals.unitPart = "";
        vals.decimalPart = "";
        if (line.price !== 0 && !line.combo_parent_id) {
            vals.displayPriceUnit = `${qty} ${uom} x ${line.currencyDisplayPriceUnit} / ${uom}`;
        }
        return vals;
    },
});
