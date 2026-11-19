/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { ClosePosPopup } from "@point_of_sale/app/components/popups/closing_popup/closing_popup";

patch(ClosePosPopup.prototype, {
    getInitialState() {
        const initialState = super.getInitialState();
        if (this.pos.config.show_closing_cash_count !== false) {
            return initialState;
        }
        if (this.props.default_cash_details) {
            initialState.payments[this.props.default_cash_details.id] = {
                counted: this.env.utils.formatCurrency(
                    this.props.default_cash_details.amount,
                    false
                ),
            };
        }
        return initialState;
    },
});
