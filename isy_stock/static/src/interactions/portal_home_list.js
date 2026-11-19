import { patch } from "@web/core/utils/patch";
import { PortalHomeCounters } from "@portal/interactions/portal_home_counters";

const TUTORIALS_TITLE = "odoo tutorials";

const ISY_PORTAL_PATHS = [
    "/my/odoo-tutorials",
    "/my/stock_inventories",
    "/my/isy_stock_report_teacher",
    "/my/isy_stock_report",
    "/my/schedule_return_list",
    "/my/payslip_process_requests",
    "/my/leave_request",
    "/my/acknowledgment",
    "/my/technology_requests",
    "/my/maintenance_requests",
    "/my/transportation_requests",
    "/my/schedule_requests",
    "/my/audio_requests",
    "/my/clinic_requests",
    "/my/communication_requests",
    "/my/transportation_logbooks",
    "/my/generator_usage_logbooks",
    "/my/vehicle_generator_logbooks",
];

function cardHref(card) {
    return (card.querySelector("a")?.getAttribute("href") || "").trim();
}

function cardTitle(card) {
    return (card.querySelector("a")?.getAttribute("title") || "").trim();
}

function isIsyPortalCard(card) {
    const href = cardHref(card);
    if (href.includes("stationery.isyedu.org")) {
        return true;
    }
    const path = href.split("?")[0];
    return ISY_PORTAL_PATHS.some((allowed) => path === allowed);
}

function keepIsyPortalCards(root) {
    if (!root) {
        return;
    }
    for (const card of [...root.querySelectorAll(".o_portal_index_card")]) {
        if (!isIsyPortalCard(card)) {
            card.remove();
        }
    }
}

function sortPortalDocCards(root) {
    if (!root) {
        return;
    }
    const cards = [...root.querySelectorAll(".o_portal_index_card")];
    cards.sort((a, b) => {
        const titleA = cardTitle(a);
        const titleB = cardTitle(b);
        const pinA = titleA.toLowerCase() === TUTORIALS_TITLE;
        const pinB = titleB.toLowerCase() === TUTORIALS_TITLE;
        if (pinA !== pinB) {
            return pinA ? -1 : 1;
        }
        return titleA.localeCompare(titleB, undefined, { sensitivity: "base" });
    });
    for (const card of cards) {
        root.appendChild(card);
    }
}

patch(PortalHomeCounters.prototype, {
    /**
     * Keep every ISY portal request visible, including zero counts,
     * matching the v17 list on /my.
     */
    getCountersAlwaysDisplayed() {
        const always = super.getCountersAlwaysDisplayed(...arguments);
        const needed = [...this.el.querySelectorAll("[data-placeholder_count]")].map(
            (el) => el.dataset.placeholder_count
        );
        return [...new Set([...always, ...needed])];
    },

    async willStart() {
        keepIsyPortalCards(this.el.querySelector(".o_portal_docs"));
        return super.willStart(...arguments);
    },

    async updateCounters() {
        const result = await super.updateCounters(...arguments);
        const root = this.el.querySelector(".o_portal_docs");
        keepIsyPortalCards(root);
        sortPortalDocCards(root);
        return result;
    },
});
