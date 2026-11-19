/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import OrderPaymentValidation from "@point_of_sale/app/utils/order_payment_validation";
import { makeAwaitable } from "@point_of_sale/app/utils/make_awaitable_dialog";
import { TextInputPopup } from "@point_of_sale/app/components/popups/text_input_popup/text_input_popup";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

function normalizeCardBarcode(barcode) {
    return (barcode || "").trim().replace(/^0+/, "") || "0";
}

function localPartnerByCardBarcode(pos, barcode) {
    const raw = (barcode || "").trim();
    const stripped = normalizeCardBarcode(raw);
    return pos.models["res.partner"].getAll().find((partner) => {
        const card = partner.card_barcode;
        return card === raw || card === stripped || normalizeCardBarcode(card) === stripped;
    });
}

async function findPartnerByCardBarcode(pos, barcode) {
    const raw = (barcode || "").trim();
    if (!raw) {
        return false;
    }
    const local = localPartnerByCardBarcode(pos, raw);
    if (local) {
        return local;
    }
    const stripped = normalizeCardBarcode(raw);
    const partners = await pos.data.searchRead("res.partner", [
        "|",
        ["card_barcode", "=", raw],
        ["card_barcode", "=", stripped],
    ]);
    return partners.length ? partners[0] : false;
}

function checkCardBalance(pos, order, partner) {
    const totalAmount = order.priceIncl;
    if (partner.card_balance >= totalAmount) {
        return true;
    }
    pos.dialog.add(AlertDialog, {
        title: _t("Insufficient Balance"),
        body: _t(
            "Customer %s has only %s, which is less than the required amount %s.",
            partner.name,
            partner.card_balance,
            totalAmount
        ),
    });
    return false;
}

async function scanCardAndSetPartner(pos, order) {
    const barcode = await makeAwaitable(pos.dialog, TextInputPopup, {
        title: _t("Scan Card Barcode"),
        startingValue: "",
        placeholder: _t("Enter or scan card barcode..."),
    });
    if (!barcode) {
        return false;
    }
    const partner = await findPartnerByCardBarcode(pos, barcode);
    if (!partner) {
        pos.dialog.add(AlertDialog, {
            title: _t("Card Not Found"),
            body: _t("No customer found with this card."),
        });
        return false;
    }
    if (!checkCardBalance(pos, order, partner)) {
        return false;
    }
    order.setPartner(partner);
    order.uiState.isyCardScanned = true;
    return partner;
}

patch(PaymentScreen.prototype, {
    onMounted() {
        // Opening Payment must not pre-select a method (Odoo adds one when
        // there is a single method, and the numpad can add the first method
        // because [].every() is true).
        this._preventAutoPaymentMethod = true;
        super.onMounted();
        this._preventAutoPaymentMethod = false;
    },

    async addNewPaymentLine(paymentMethod) {
        if (this._preventAutoPaymentMethod) {
            return false;
        }
        if (paymentMethod.use_card) {
            const partner = await scanCardAndSetPartner(this.pos, this.currentOrder);
            if (!partner) {
                return false;
            }
        }
        return await super.addNewPaymentLine(paymentMethod);
    },

    updateSelectedPaymentline(amount = false) {
        if (!this.paymentLines.length) {
            return;
        }
        return super.updateSelectedPaymentline(amount);
    },
});

patch(OrderPaymentValidation.prototype, {
    async isOrderValid(isForceValidate) {
        if ((await this._askForCardIfRequired()) === false) {
            return false;
        }
        return await super.isOrderValid(...arguments);
    },

    async _askForCardIfRequired() {
        const paymentLines = this.order.payment_ids;
        const useCard = paymentLines.filter((payment) => payment.payment_method_id.use_card);
        if (paymentLines.some((payment) => payment.amount < 0)) {
            this.pos.dialog.add(AlertDialog, {
                title: _t("Negative Payment"),
                body: _t("Negative payments are not allowed."),
            });
            return false;
        }
        if (!useCard.length) {
            return true;
        }
        if (this.order.uiState.isyCardScanned && this.order.getPartner()) {
            return checkCardBalance(this.pos, this.order, this.order.getPartner());
        }
        return Boolean(await scanCardAndSetPartner(this.pos, this.order));
    },
});
