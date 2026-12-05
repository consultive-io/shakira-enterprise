/** @odoo-module **/

import { Component, onWillStart, status, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

export class MoReportDashboard extends Component {
    static template = "custom_mo_report_consultive.MoDashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        this.state = useState({
            loading: true,
            meta: { has_data: false },
            kpis: {},
            warehouses: [],
            expandedProducts: {},
            collapsedWarehouses: {},
            collapsedCategories: {},
        });

        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        if (status(this) === "destroyed") {
            return;
        }
        this.state.loading = true;
        try {
            const data = await this.orm.call("mo.report.line", "get_dashboard_data", []);
            if (status(this) === "destroyed") {
                return;
            }
            this.state.meta = data.meta || { has_data: false };
            this.state.kpis = data.kpis || {};
            this.state.warehouses = data.warehouses || [];
            this.state.expandedProducts = {};
            this.state.collapsedWarehouses = {};
            this.state.collapsedCategories = {};
        } finally {
            if (status(this) !== "destroyed") {
                this.state.loading = false;
            }
        }
    }

    productKey(whId, prodId) {
        return `${whId}_${prodId}`;
    }

    catKey(whId, catId) {
        return `${whId}_${catId}`;
    }

    toggleProduct(whId, prodId) {
        const key = this.productKey(whId, prodId);
        this.state.expandedProducts[key] = !this.state.expandedProducts[key];
    }

    isProductExpanded(whId, prodId) {
        return !!this.state.expandedProducts[this.productKey(whId, prodId)];
    }

    toggleWarehouse(whId) {
        this.state.collapsedWarehouses[whId] = !this.state.collapsedWarehouses[whId];
    }

    isWarehouseCollapsed(whId) {
        return !!this.state.collapsedWarehouses[whId];
    }

    toggleCategory(whId, catId) {
        const key = this.catKey(whId, catId);
        this.state.collapsedCategories[key] = !this.state.collapsedCategories[key];
    }

    isCategoryCollapsed(whId, catId) {
        return !!this.state.collapsedCategories[this.catKey(whId, catId)];
    }

    expandAllDates() {
        for (const wh of this.state.warehouses) {
            this.state.collapsedWarehouses[wh.bucket_key] = false;
            for (const cat of wh.categories) {
                this.state.collapsedCategories[this.catKey(wh.bucket_key, cat.categ_id)] = false;
                for (const prod of cat.products) {
                    this.state.expandedProducts[this.productKey(wh.bucket_key, prod.product_id)] = true;
                }
            }
        }
    }

    collapseAllDates() {
        this.state.expandedProducts = {};
    }

    formatQty(val) {
        const num = Number(val || 0);
        return num.toLocaleString(undefined, {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
        });
    }

    formatDate(isoStr) {
        if (!isoStr || typeof isoStr !== "string") {
            return isoStr || "";
        }
        const parts = isoStr.split("-");
        return parts.length === 3 ? `${parts[2]}-${parts[1]}-${parts[0]}` : isoStr;
    }

    async openFilters() {
        const wizardId = this.state.meta.wizard_id;
        const actionDesc = {
            type: "ir.actions.act_window",
            name: "Manufacturing Production Report Filters",
            res_model: "mo.report.wizard",
            view_mode: "form",
            views: [[false, "form"]],
            target: "new",
            context: { from_mo_dashboard: true },
        };
        if (wizardId) {
            actionDesc.res_id = wizardId;
        }
        await this.action.doAction(actionDesc, {
            onClose: async () => {
                if (status(this) !== "destroyed") {
                    await this.loadData();
                }
            },
        });
    }

    downloadExcel() {
        const wizardId = this.state.meta.wizard_id;
        if (!wizardId) {
            this.notification.add(
                "Please select Date Range & Product/Category filters first.",
                { type: "warning" }
            );
            this.openFilters();
            return;
        }
        window.location.href = `/custom_mo_report_consultive/download/${wizardId}`;
    }

    async openMoves(warehouseId, productId, dateFrom, dateTo, kind, companyId) {
        const act = await this.orm.call(
            "mo.report.line",
            "action_open_moves",
            [warehouseId, productId, dateFrom, dateTo, kind, companyId || false]
        );
        if (act && act.type !== "ir.actions.act_window_close") {
            await this.action.doAction(act);
        }
    }
}

registry
    .category("actions")
    .add("custom_mo_report_consultive.mo_dashboard", MoReportDashboard);
