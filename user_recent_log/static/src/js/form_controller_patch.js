import { FormController } from "@web/views/form/form_controller";
import { patch } from "@web/core/utils/patch";

patch(FormController.prototype, {
    onWillLoadRoot(config) {
        super.onWillLoadRoot(...arguments);
        const resModel = config?.resModel || this.props.resModel;
        const resId = config?.resId || this.props.resId;
        this._logUserRecentActivity(resModel, resId, false);
    },

    async onWillSaveRecord(record, changes) {
        const result = await super.onWillSaveRecord(...arguments);
        this._logUserRecentActivity(record.resModel, record.resId, changes || false);
        return result;
    },

    _logUserRecentActivity(resModel, resId, changes) {
        if (!resModel || resModel === "user.recent.log" || !resId) {
            return;
        }
        this.orm
            .call("user.recent.log", "get_recent_log", [resModel, resId, changes || false])
            .catch(() => {});
    },
});
