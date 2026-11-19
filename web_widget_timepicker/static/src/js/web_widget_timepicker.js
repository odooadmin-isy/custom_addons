/* Copyright 2016 Vividlab <http://www.vividlab.de>
 * Copyright 2017 Kaushal Prajapati <kbprajapati@live.com>
 * Copyright 2019 Alexandre Díaz <dev@redneboa.es>
 * License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl). */

import { Component } from "@odoo/owl";
import { Time } from "@web/core/l10n/time";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { TimePicker } from "@web/core/time_picker/time_picker";
import { formatFloatTime } from "@web/views/fields/formatters";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

function floatToTime(value) {
    if (value === false || value === null || value === undefined) {
        return false;
    }
    const abs = Math.abs(Number(value) || 0);
    const wholeHours = Math.floor(abs);
    let hour = wholeHours % 24;
    let minute = Math.round((abs - wholeHours) * 60);
    if (minute === 60) {
        hour = (hour + 1) % 24;
        minute = 0;
    }
    return new Time({ hour, minute });
}

function timeToFloat(time) {
    if (!time) {
        return 0;
    }
    return time.hour + time.minute / 60 + (time.second || 0) / 3600;
}

export class TimePickerField extends Component {
    static template = "web_widget_timepicker.TimePickerField";
    static components = { TimePicker };
    static props = {
        ...standardFieldProps,
        stepping: { type: Number, optional: true },
    };
    static defaultProps = {
        stepping: 5,
    };

    get timeValue() {
        return floatToTime(this.props.record.data[this.props.name]);
    }

    get formattedValue() {
        return formatFloatTime(this.props.record.data[this.props.name]);
    }

    get minutesRounding() {
        return this.props.stepping || 5;
    }

    onTimeChange(time) {
        this.props.record.update({
            [this.props.name]: timeToFloat(time),
        });
    }

    onInvalid() {
        this.props.record.setInvalidField(this.props.name);
    }
}

export const timePickerField = {
    component: TimePickerField,
    displayName: _t("Timepicker"),
    supportedTypes: ["float"],
    isEmpty: () => false,
    supportedOptions: [
        {
            label: _t("Stepping (minutes)"),
            name: "stepping",
            type: "number",
            default: 5,
        },
    ],
    extractProps: ({ options }) => ({
        stepping: Number(options.stepping || options.datepicker?.stepping || 5),
    }),
};

registry.category("fields").add("timepicker", timePickerField);
