import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class ThreeWayOpenOrderField extends Component {
    static template = "consultive_sale_three_way_match.ThreeWayOpenOrderField";
    static props = { ...standardFieldProps };

    setup() {
        this.action = useService("action");
    }

    async onClick(ev) {
        ev.preventDefault();
        ev.stopPropagation();
        const order = this.props.record.data.order_id;
        const orderId = Array.isArray(order) ? order[0] : order && (order.id || order.resId);
        if (!orderId) {
            return;
        }
        await this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "sale.order",
            res_id: orderId,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

export const threeWayOpenOrderField = {
    component: ThreeWayOpenOrderField,
    supportedTypes: ["many2one"],
};

registry.category("fields").add("three_way_open_order", threeWayOpenOrderField);
