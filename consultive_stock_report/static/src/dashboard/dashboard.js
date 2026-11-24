/** @odoo-module **/

import { Component, useEffect, onWillUnmount, onWillStart, useRef, useState } from "@odoo/owl";
import { loadBundle } from "@web/core/assets";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

const PALETTE = [
    "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6",
    "#ec4899", "#14b8a6"];
const FLOW_BUCKETS = [
    "purchase", "purchase_return", "manufacture_in", "unbuild",
    "mo_component", "mo_component_return", "sales", "sales_return",
    "scraps", "internal_in", "internal_out", "adjustment_in",
    "adjustment_out", "repair_in", "repair_out"];

export class StockDashboard extends Component {
    static template = "consultive_stock_report.StockDashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.rootRef = useRef("root");
        this.state = useState({
            loading: true,
            data: null,
            error: "",
            period: "day",
            rangeFrom: "",
            rangeMode: "",
            anchor: "",
            pickerOpen: false,
            rangeTo: "",
            whFilter: "all",
        });
        this.charts = [];
        onWillStart(async () => {
            await loadBundle("web.chartjs_lib");
            await this.loadData();
        });
        // (Re)draw the charts whenever the report data changes and the DOM
        // is attached (this.el is not reliable in client actions).
        useEffect(
            (data) => {
                if (data && this.rootRef.el) {
                    this.renderAllCharts();
                }
            },
            () => [this.state.data, this.state.period, this.state.rangeFrom, this.state.rangeTo]
        );
        onWillUnmount(() => this.destroyCharts());
    }

    async loadData() {
        this.state.loading = true;
        try {
            this.state.data = await this.orm.call(
                "stock.report.line", "get_dashboard_data", [], {});
            this.state.error = "";
        } catch (error) {
            this.state.error = error?.data?.message || String(error);
            this.state.data = null;
        } finally {
            this.state.loading = false;
        }
    }

    async refresh() {
        await this.loadData();
        // The useEffect in setup() re-renders the charts on data change.
    }

    // ------------------------------------------------------------------
    // Formatting helpers
    // ------------------------------------------------------------------

    fmt(value) {
        if (value === undefined || value === null || isNaN(value)) {
            return "-";
        }
        const clean = Math.abs(value) < 1e-9 ? 0 : value;
        const formatted = new Intl.NumberFormat(undefined, {
            maximumFractionDigits: 2,
        }).format(clean);
        return formatted === "-0" ? "0" : formatted;
    }

    get kpiCards() {
        const kpis = this.state.data?.kpis || {};
        const sum = (...keys) => keys.reduce((a, k) => a + (kpis[k] || 0), 0);
        // Server values are signed (+ in / - out); outflow cards are shown
        // as positive magnitudes, like the report spec.
        // Transfers include internal transfers, inventory adjustments and
        // repair orders, so the cards add up to the closing balance.
        return [
            { label: _t("Opening Balance"), value: kpis.opening_balance || 0, color: "o_stock_grey" },
            { label: _t("Purchase"), value: sum("purchase", "purchase_return"), color: "o_stock_blue" },
            { label: _t("Manufacturing"), value: sum("manufacture_in", "unbuild"), color: "o_stock_teal" },
            { label: _t("Transfer In"), value: sum("internal_in", "adjustment_in", "repair_in"), color: "o_stock_green" },
            { label: _t("Sales"), value: -sum("sales", "sales_return"), color: "o_stock_purple" },
            { label: _t("Consumption"), value: -sum("mo_component", "mo_component_return"), color: "o_stock_orange" },
            { label: _t("Transfer Out"), value: -sum("internal_out", "adjustment_out", "repair_out"), color: "o_stock_brown" },
            { label: _t("Scraps"), value: -sum("scraps"), color: "o_stock_red" },
            { label: _t("Closing Balance"), value: kpis.balance || 0, color: "o_stock_grey" },
        ];
    }

    isWhSelected(id) {
        return this.state.whFilter === String(id);
    }

    get visibleWarehouses() {
        const whs = this.state.data?.warehouses || [];
        if (this.state.whFilter === "all") {
            return whs;
        }
        return whs.filter((w) => String(w.id) === this.state.whFilter);
    }

    get filterParams() {
        const f = this.state.data?.filters;
        if (!f) {
            return [];
        }
        const params = [];
        const joinLimited = (items, limit = 8) => (
            items.length <= limit
                ? items.join(", ")
                : `${items.slice(0, limit).join(", ")} (+${items.length - limit} more)`
        );
        if (f.boms?.length) {
            params.push({ label: _t("BOM"), value: joinLimited(f.boms) });
        } else {
            if (f.categories?.length) {
                params.push({ label: _t("Category"), value: joinLimited(f.categories) });
            }
            if (f.products?.length) {
                params.push({ label: _t("Product"), value: joinLimited(f.products) });
            }
        }
        if (f.warehouses?.length) {
            params.push({ label: _t("Warehouse"), value: f.warehouses.join(", ") });
        }
        if (f.companies?.length) {
            params.push({ label: _t("Company"), value: f.companies.join(", ") });
        }
        return params;
    }

    get filterSummary() {
        const data = this.state.data;
        if (!data) {
            return "";
        }
        return `${data.filters?.date_from || ""} → ${data.filters?.date_to || ""}`;
    }

    // ------------------------------------------------------------------
    // Charts
    // ------------------------------------------------------------------

    async renderAllCharts() {
        this.destroyCharts();
        if (!this.state.data) {
            return;
        }
        await this.renderBalanceChart();
        await this.renderMovementChart();
    }

    destroyCharts() {
        for (const chart of this.charts) {
            chart?.destroy();
        }
        this.charts = [];
    }

    fmtDate(iso) {
        if (!iso) {
            return "";
        }
        const [y, m, d] = iso.split("-");
        return y && m && d ? `${d}/${m}/${y}` : iso;
    }

    get rootEl() {
        return this.rootRef.el;
    }

    setPeriod(period) {
        this.state.period = period;
    }

    // ---- Odoo-style date range picker (Month / Quarter / Year / Custom) ----

    _anchorDate() {
        const iso = this.state.anchor || this.state.data?.filters?.date_to
            || new Date().toISOString().slice(0, 10);
        const [y, m, d] = iso.split("-").map(Number);
        return { y, m, d };
    }

    _iso(y, m, d) {
        const dt = new Date(Date.UTC(y, m - 1, d));
        return dt.toISOString().slice(0, 10);
    }

    _lastDay(y, m) {
        return new Date(Date.UTC(y, m, 0)).getUTCDate();
    }

    _rangeFor(mode) {
        const { y, m } = this._anchorDate();
        if (mode === "year") {
            return [this._iso(y, 1, 1), this._iso(y, 12, 31)];
        }
        if (mode === "quarter") {
            const q = Math.floor((m - 1) / 3);
            return [this._iso(y, q * 3 + 1, 1), this._iso(y, q * 3 + 3, this._lastDay(y, q * 3 + 3))];
        }
        return [this._iso(y, m, 1), this._iso(y, m, this._lastDay(y, m))];
    }

    pickLabel(mode) {
        const [from, to] = this._rangeFor(mode);
        const fmt = (iso, opts) => new Date(iso + "T00:00:00Z").toLocaleDateString(
            undefined, { ...opts, timeZone: "UTC" });
        if (mode === "year") {
            return from.slice(0, 4);
        }
        if (mode === "quarter") {
            return `${fmt(from, { month: "short" })} - ${fmt(to, { month: "short" })} ${to.slice(0, 4)}`;
        }
        return fmt(from, { month: "long", year: "numeric" });
    }

    get rangeButtonLabel() {
        const { rangeMode, rangeFrom, rangeTo } = this.state;
        if (!rangeMode) {
            return _t("Whole period");
        }
        if (rangeMode === "custom") {
            return `${this.fmtDate(rangeFrom) || "…"} → ${this.fmtDate(rangeTo) || "…"}`;
        }
        return this.pickLabel(rangeMode);
    }

    togglePicker() {
        this.state.pickerOpen = !this.state.pickerOpen;
    }

    selectMode(mode) {
        this.state.rangeMode = mode;
        if (mode === "custom") {
            if (!this.state.rangeFrom) {
                this.state.rangeFrom = this.state.data?.filters?.date_from || "";
            }
            if (!this.state.rangeTo) {
                this.state.rangeTo = this.state.data?.filters?.date_to || "";
            }
            return;
        }
        [this.state.rangeFrom, this.state.rangeTo] = this._rangeFor(mode);
    }

    shiftMode(mode, delta) {
        const { y, m, d } = this._anchorDate();
        const step = mode === "year" ? 12 : mode === "quarter" ? 3 : 1;
        const total = y * 12 + (m - 1) + delta * step;
        const ny = Math.floor(total / 12);
        const nm = (total % 12) + 1;
        this.state.anchor = this._iso(ny, nm, Math.min(d, this._lastDay(ny, nm)));
        this.selectMode(mode);
    }

    setRange(field, value) {
        this.state[field] = value || "";
        this.state.rangeMode = "custom";
    }

    clearRange() {
        this.state.rangeFrom = "";
        this.state.rangeTo = "";
        this.state.rangeMode = "";
        this.state.anchor = "";
        this.state.pickerOpen = false;
    }

    keyOf(date) {
        switch (this.state.period) {
            case "month":
                return date.slice(0, 7);
            case "quarter":
                return `${date.slice(0, 4)}-Q${Math.floor((Number(date.slice(5, 7)) - 1) / 3) + 1}`;
            default:
                return date;
        }
    }

    labelOf(key) {
        const period = this.state.period;
        if (period === "month") {
            const [y, m] = key.split("-");
            return new Date(Number(y), Number(m) - 1, 1).toLocaleDateString(
                undefined, { month: "short", year: "numeric" });
        }
        if (period === "quarter") {
            const [y, q] = key.split("-");
            return `${q} ${y}`;
        }
        return this.fmtDate(key);
    }

    /** Days of a warehouse inside the custom date range (if any). */
    rangeDays(warehouse) {
        const { rangeFrom, rangeTo } = this.state;
        return (warehouse.days || []).filter((d) =>
            (!rangeFrom || d.date >= rangeFrom) && (!rangeTo || d.date <= rangeTo));
    }

    /** Table rows: days inside the range, rolled up to day/month/quarter. */
    tableRows(warehouse) {
        let days = this.rangeDays(warehouse);
        if (this.state.data?.filters?.hide_zero_days) {
            days = days.filter((d) => this.hasTransaction(d));
        }
        const groups = new Map();
        for (const d of days) {
            const key = this.keyOf(d.date);
            let row = groups.get(key);
            if (!row) {
                row = {
                    key, label: this.labelOf(key),
                    opening_balance: d.opening_balance,
                    net_purchase: 0, net_manufacture: 0, net_consumption: 0,
                    net_sales: 0, scraps_shown: 0, other_transfers: 0,
                };
                groups.set(key, row);
            }
            for (const f of ["net_purchase", "net_manufacture", "net_consumption",
                "net_sales", "scraps_shown", "other_transfers"]) {
                row[f] += d[f] || 0;
            }
            row.balance = d.balance; // ascending: last wins
        }
        return [...groups.values()];
    }

    hasTransaction(d) {
        return [d.net_purchase, d.net_manufacture, d.net_consumption, d.net_sales,
            d.scraps_shown, d.other_transfers].some((v) => Math.abs(v) > 1e-9);
    }

    /** Group the (range-filtered) daily rows by day, month or quarter. */
    get series() {
        const warehouses = (this.state.data?.warehouses || []).map((wh) => ({
            ...wh, days: this.rangeDays(wh),
        }));
        const keyOf = (date) => this.keyOf(date);
        const keys = new Set();
        const balances = warehouses.map((wh) => {
            const map = new Map();
            for (const day of wh.days || []) {
                const key = keyOf(day.date);
                keys.add(key);
                map.set(key, day.balance); // days are ascending: last wins
            }
            return { name: wh.name, map };
        });
        const labelKeys = [...keys].sort();
        const inflow = Object.fromEntries(labelKeys.map((k) => [k, 0]));
        const outflow = Object.fromEntries(labelKeys.map((k) => [k, 0]));
        for (const wh of warehouses) {
            for (const day of wh.days || []) {
                const key = keyOf(day.date);
                for (const bucket of FLOW_BUCKETS) {
                    const v = day[bucket] || 0;
                    if (v > 0) {
                        inflow[key] += v;
                    } else {
                        outflow[key] += -v;
                    }
                }
            }
        }
        const fmtLabel = (key) => this.labelOf(key);
        return {
            labels: labelKeys.map(fmtLabel),
            balances: balances.map((b) => ({
                name: b.name,
                data: labelKeys.map((k) => b.map.get(k) ?? null),
            })),
            inflow: labelKeys.map((k) => inflow[k]),
            outflow: labelKeys.map((k) => outflow[k]),
        };
    }

    get chartTheme() {
        const style = getComputedStyle(document.documentElement);
        const text = style.getPropertyValue("--body-color").trim() || "#495057";
        return { text, grid: "rgba(128,128,128,0.15)" };
    }

    commonOptions(title) {
        const theme = this.chartTheme;
        return {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            animation: { duration: 500 },
            plugins: {
                title: {
                    display: true, text: title, color: theme.text,
                    align: "start", font: { size: 14, weight: "600" },
                    padding: { bottom: 12 },
                },
                legend: {
                    position: "bottom",
                    labels: {
                        color: theme.text, usePointStyle: true,
                        pointStyle: "circle", boxWidth: 8,
                    },
                },
                tooltip: {
                    backgroundColor: "rgba(33,37,41,0.92)",
                    padding: 10, cornerRadius: 8, boxPadding: 4,
                    callbacks: {
                        label: (ctx) =>
                            ` ${ctx.dataset.label}: ${this.fmt(ctx.parsed.y)}`,
                    },
                },
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: theme.text, maxRotation: 0, autoSkip: true, maxTicksLimit: 12 },
                    border: { display: false },
                },
                y: {
                    grid: { color: theme.grid },
                    ticks: { color: theme.text, callback: (v) => this.fmt(v) },
                    border: { display: false },
                },
            },
        };
    }

    renderBalanceChart() {
        const canvas = this.rootEl?.querySelector("#o_stock_balance_chart");
        if (!canvas || !this.state.data?.warehouses?.length) {
            return;
        }
        const { labels, balances } = this.series;
        const ctx = canvas.getContext("2d");
        const datasets = balances.map((wh, i) => {
            const color = PALETTE[i % PALETTE.length];
            const gradient = ctx.createLinearGradient(0, 0, 0, 300);
            gradient.addColorStop(0, color + "55");
            gradient.addColorStop(1, color + "00");
            return {
                label: wh.name,
                data: wh.data,
                borderColor: color,
                backgroundColor: gradient,
                fill: true,
                tension: 0.35,
                borderWidth: 2.5,
                pointRadius: labels.length > 45 ? 0 : 3,
                pointHoverRadius: 6,
                pointBackgroundColor: color,
            };
        });
        const options = this.commonOptions(
            this.state.period === "day"
                ? _t("Daily Balance per Warehouse")
                : _t("Period-end Balance per Warehouse"));
        this.charts.push(new Chart(canvas, {
            type: "line", data: { labels, datasets }, options,
        }));
    }

    renderMovementChart() {
        const canvas = this.rootEl?.querySelector("#o_stock_movement_chart");
        if (!canvas || !this.state.data?.warehouses?.length) {
            return;
        }
        const { labels, inflow, outflow } = this.series;
        const net = inflow.map((v, i) => v - outflow[i]);
        const options = this.commonOptions(
            this.state.period === "day"
                ? _t("Stock In vs Out by Day")
                : this.state.period === "month"
                    ? _t("Stock In vs Out by Month")
                    : _t("Stock In vs Out by Quarter"));
        this.charts.push(new Chart(canvas, {
            data: {
                labels,
                datasets: [
                    {
                        type: "bar", label: _t("In"), data: inflow,
                        backgroundColor: "#20c997", borderRadius: 6,
                        maxBarThickness: 28, order: 2,
                    },
                    {
                        type: "bar", label: _t("Out"),
                        data: outflow.map((v) => -v),
                        backgroundColor: "#ff6b6b", borderRadius: 6,
                        maxBarThickness: 28, order: 2,
                    },
                    {
                        type: "line", label: _t("Net"), data: net,
                        borderColor: "#4f46e5", backgroundColor: "#4f46e5",
                        borderWidth: 2.5, tension: 0.35, order: 1,
                        pointRadius: labels.length > 45 ? 0 : 3,
                    },
                ],
            },
            options,
        }));
    }

    // ------------------------------------------------------------------
    // Actions
    // ------------------------------------------------------------------

    openFilters() {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: _t("Stock Report Filters"),
            res_model: "stock.report.wizard",
            views: [[false, "form"]],
            target: "new",
            context: { dialog_size: "large" },
        });
    }

    openLines(viewType = "list") {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: _t("Stock Report Lines"),
            res_model: "stock.report.line",
            view_mode: "list,pivot,graph",
            views: [[false, viewType]],
            domain: [["user_id", "=", this.sessionUid]],
            context: { search_default_day_rows: 1 },
        });
    }

    prepareDownload(kind) {
        const runId = this.state.data?.run_id;
        if (!runId) {
            this.notification.add(
                _t("This report has expired. Use Filters to run it again, then download."),
                { type: "warning" });
            return;
        }
        window.location.href =
            `/consultive_stock_report/download/${kind}/${runId}`;
    }

    get sessionUid() {
        return user.userId;
    }
}

registry.category("actions").add(
    "consultive_stock_report.stock_dashboard", StockDashboard);
