/** @odoo-module **/

import { Component, onWillStart, status, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

export class BomInvReportDashboard extends Component {
    static template = "bom_inv_report_consultive.BomInvDashboard";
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
            expandedBoms: {},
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
            const data = await this.orm.call("bom.inv.report.line", "get_dashboard_data", []);
            if (status(this) === "destroyed") {
                return;
            }
            this.state.meta = data.meta || { has_data: false };
            this.state.kpis = data.kpis || {};
            this.state.warehouses = data.warehouses || [];
            this.state.expandedProducts = {};
            this.state.expandedBoms = {};
            this.state.collapsedWarehouses = {};
            this.state.collapsedCategories = {};
        } finally {
            if (status(this) !== "destroyed") {
                this.state.loading = false;
            }
        }
    }

    catKey(bucketKey, catId) {
        return `${bucketKey}_${catId}`;
    }

    prodKey(bucketKey, fgId) {
        return `${bucketKey}_${fgId}`;
    }

    bomKey(bucketKey, fgId, bomId) {
        return `${bucketKey}_${fgId}_${bomId}`;
    }

    toggleWarehouse(bucketKey) {
        this.state.collapsedWarehouses[bucketKey] = !this.state.collapsedWarehouses[bucketKey];
    }

    isWarehouseCollapsed(bucketKey) {
        return !!this.state.collapsedWarehouses[bucketKey];
    }

    toggleCategory(bucketKey, catId) {
        const key = this.catKey(bucketKey, catId);
        this.state.collapsedCategories[key] = !this.state.collapsedCategories[key];
    }

    isCategoryCollapsed(bucketKey, catId) {
        return !!this.state.collapsedCategories[this.catKey(bucketKey, catId)];
    }

    toggleProduct(bucketKey, fgId, bomIds = []) {
        const key = this.prodKey(bucketKey, fgId);
        const next = !this.state.expandedProducts[key];
        this.state.expandedProducts[key] = next;
        // When expanding a product, also expand its BoMs cleanly so user immediately sees components
        if (next) {
            for (const bid of bomIds) {
                this.state.expandedBoms[this.bomKey(bucketKey, fgId, bid)] = true;
            }
        }
    }

    isProductExpanded(bucketKey, fgId) {
        return !!this.state.expandedProducts[this.prodKey(bucketKey, fgId)];
    }

    toggleBom(bucketKey, fgId, bomId) {
        const key = this.bomKey(bucketKey, fgId, bomId);
        this.state.expandedBoms[key] = !this.state.expandedBoms[key];
    }

    isBomExpanded(bucketKey, fgId, bomId) {
        return !!this.state.expandedBoms[this.bomKey(bucketKey, fgId, bomId)];
    }

    expandAll() {
        for (const wh of this.state.warehouses) {
            this.state.collapsedWarehouses[wh.bucket_key] = false;
            for (const cat of wh.categories) {
                this.state.collapsedCategories[this.catKey(wh.bucket_key, cat.categ_id)] = false;
                for (const prod of cat.products) {
                    this.state.expandedProducts[this.prodKey(wh.bucket_key, prod.fg_product_id)] = true;
                    for (const bom of prod.boms) {
                        this.state.expandedBoms[this.bomKey(wh.bucket_key, prod.fg_product_id, bom.bom_id)] = true;
                    }
                }
            }
        }
    }

    collapseAll() {
        this.state.expandedProducts = {};
        this.state.expandedBoms = {};
    }

    formatQty(val) {
        const num = Number(val || 0);
        return num.toLocaleString(undefined, {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
        });
    }

    formatInt(val) {
        const num = Number(val || 0);
        return Math.round(num).toLocaleString();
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
            name: "BoM Component Inventory Filters",
            res_model: "bom.inv.report.wizard",
            view_mode: "form",
            views: [[false, "form"]],
            target: "new",
            context: { from_bom_inv_dashboard: true },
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
                "Please select Date Range & Filters first.",
                { type: "warning" }
            );
            this.openFilters();
            return;
        }
        window.location.href = `/bom_inv_report_consultive/download/${wizardId}`;
    }

    async openMoves(warehouseId, componentId, dateFrom, dateTo, kind, companyId) {
        const act = await this.orm.call(
            "bom.inv.report.line",
            "action_open_moves",
            [warehouseId, componentId, dateFrom, dateTo, kind, companyId || false]
        );
        if (act && act.type !== "ir.actions.act_window_close") {
            await this.action.doAction(act);
        }
    }
}

registry
    .category("actions")
    .add("bom_inv_report_consultive.bom_inv_dashboard", BomInvReportDashboard);
