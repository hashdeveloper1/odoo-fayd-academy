import { proxy, useListener } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";
import { NavBar } from "@web/webclient/navbar/navbar";

patch(NavBar.prototype, {
    setup() {
        super.setup(...arguments);
        this.faydHome = proxy({
            open: false,
            query: "",
        });
        useListener(window, "keydown", (ev) => {
            if (ev.key === "Escape" && this.faydHome.open) {
                this.closeFaydHome();
            }
        });
    },

    toggleFaydHome() {
        this.faydHome.open = !this.faydHome.open;
        if (this.faydHome.open) {
            this.faydHome.query = "";
            setTimeout(() => {
                const inp = document.getElementById("faydEntHomeSearch");
                if (inp) inp.focus();
            }, 40);
        }
    },

    closeFaydHome() {
        this.faydHome.open = false;
        this.faydHome.query = "";
    },

    onFaydHomeSearch(ev) {
        this.faydHome.query = (ev.target.value || "").trim().toLowerCase();
    },

    get faydFilteredApps() {
        const apps = this.menuService.getApps() || [];
        const q = this.faydHome.query;
        if (!q) {
            return apps;
        }
        return apps.filter((app) => (app.name || "").toLowerCase().includes(q));
    },

    selectFaydApp(app) {
        this.onNavBarDropdownItemSelection(app);
        this.closeFaydHome();
    },
});
