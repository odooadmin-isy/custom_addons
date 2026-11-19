/** @odoo-module **/

import { AbstractAwaitablePopup } from "@point_of_sale/app/popup/abstract_awaitable_popup";
import { useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";

export class SelectCardCustomerPopup extends AbstractAwaitablePopup {
    static template = "isy_pos_addon.SelectCardCustomerPopup";
    static props = {
        // your own
        partners: Array,
        amountDue: { type: Number, optional: true },
        title: { type: String, optional: true },
        confirmText: { type: String, optional: true },
        cancelText: { type: String, optional: true },
        // injected by the popup service
        close: Function,
        resolve: Function,
        id: { type: [String, Number], optional: true },
        zIndex: { type: Number, optional: true },
        cancelKey: { type: [String, Boolean], optional: true },
        confirmKey: { type: [String, Boolean], optional: true },
        "*": true,   // tolerate anything else the service adds
    };
    static defaultProps = {
        title: _t("Confirm Customer"),
        confirmText: _t("Confirm"),
        cancelText: _t("Cancel"),
        amountDue: 0,
    };

    setup() {
        super.setup();
        // Preselect when there's only one match, so the cashier just hits Confirm.
        this.state = useState({
            selectedId: this.props.partners.length === 1 ? this.props.partners[0].id : null,
        });
    }

    get selected() {
        return this.props.partners.find((p) => p.id === this.state.selectedId) || null;
    }

    get canConfirm() {
        return !!this.selected && this.selected.card_balance >= this.props.amountDue;
    }

    imageUrl(partner) {
        return `/web/image?model=res.partner&id=${partner.id}&field=image_128`
            + `&unique=${encodeURIComponent(partner.write_date || "")}`;
    }

    money(v) {
        return this.env.utils.formatCurrency(v || 0);
    }

    getPayload() {
        return this.selected;
    }
}