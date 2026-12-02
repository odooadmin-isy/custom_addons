import { LeaveStatsComponent } from "@hr_holidays/leave_stats/leave_stats";
import { serializeDateTime } from "@web/core/l10n/dates";
import { patch } from "@web/core/utils/patch";

const { DateTime } = luxon;

patch(LeaveStatsComponent.prototype, {
    get thisYear() {
        return this.state.fiscalYearLabel || super.thisYear;
    },

    async loadLeaves(employee) {
        if (!employee) {
            this.state.leaves = [];
            this.state.fiscalYearLabel = "";
            return;
        }

        const onDate = (this.state.date_from || DateTime.now()).toLocal();
        const period = await this.orm.call("hr.leave", "get_leave_summary_period", [
            onDate.toISODate(),
        ]);
        this.state.fiscalYearLabel = period.label;

        const dateFrom = serializeDateTime(DateTime.fromISO(period.date_from).startOf("day"));
        const dateTo = serializeDateTime(DateTime.fromISO(period.date_to).endOf("day"));
        const leaves = await this.orm.webSearchRead(
            "hr.leave",
            [
                ["employee_id", "=", employee.id],
                ["state", "=", "validate"],
                ["date_from", "<=", dateTo],
                ["date_to", ">=", dateFrom],
            ],
            {
                specification: {
                    holiday_status_id: { fields: { display_name: {} } },
                    date_from: {},
                    date_to: {},
                    number_of_days: {},
                    number_of_hours: {},
                    leave_type_request_unit: {},
                },
            }
        );
        this.state.leaves = this.arrangeData(leaves.records);
    },
});
