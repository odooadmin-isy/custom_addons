/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { PosOrder } from "@point_of_sale/app/models/pos_order";

patch(PosOrder.prototype, {
    getCashierName() {
        return this.employee_id?.name || this.user_id?.name || "";
    },
});
