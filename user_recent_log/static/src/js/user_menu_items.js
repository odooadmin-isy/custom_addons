import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";

function recentLogsItem(env) {
    return {
        type: "item",
        id: "recent_logs",
        description: _t("Recent Logs"),
        callback: () => env.services.action.doAction("user_recent_log.action_user_activity"),
        sequence: 55,
    };
}

registry.category("user_menuitems").add("user_recent_log.recent_logs", recentLogsItem);
