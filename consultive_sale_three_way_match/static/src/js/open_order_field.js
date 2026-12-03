import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class ThreeWayOpenOrderField extends Component {
    static template = "sale_three_way_match.ThreeWayOpenOrderField";
    static props = { ...standardFieldProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
    }

    async onClick(ev) {
        ev.stopPropagation();
        if (!this.props.record.resId) {
            return;
        }
        const action = await this.orm.call(
            this.props.record.resModel,
            "action_open_order",
            [[this.props.record.resId]]
        );
        if (action) {
            await this.action.doAction(action);
        }
    }
}

export const threeWayOpenOrderField = {
    component: ThreeWayOpenOrderField,
    supportedTypes: ["many2one"],
};

registry.category("fields").add("three_way_open_order", threeWayOpenOrderField);
