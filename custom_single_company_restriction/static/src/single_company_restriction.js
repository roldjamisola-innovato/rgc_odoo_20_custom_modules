/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { session } from "@web/session";
import {
    CompanySelector,
    SwitchCompanyMenu,
} from "@web/webclient/switch_company_menu/switch_company_menu";

// ---------------------------------------------------------------------------
// Patch CompanySelector
// Enforce single-company selection when the user has the restriction flag.
// ---------------------------------------------------------------------------

patch(CompanySelector.prototype, {
    /**
     * Override switchCompany to enforce single-company selection for
     * restricted users.
     *
     * Allowed behaviours when restricted:
     *  - "loginto"  → always switches to exactly that one company (normal).
     *  - "toggle"   → if the company is already the only one selected, do
     *                 nothing (cannot deselect the last company).
     *               → if the company is not selected (or among several),
     *                 clear everything and activate only that company, then
     *                 apply immediately so the page reloads with one company.
     */
    switchCompany(mode, companyId) {
        if (session.single_company_restriction) {
            if (mode === "toggle") {
                const alreadySelected = this.selectedCompaniesIds.includes(companyId);
                const isOnlyOne =
                    alreadySelected && this.selectedCompaniesIds.length === 1;

                if (isOnlyOne) {
                    // Already the sole active company – nothing to do.
                    return;
                }

                // Whether the user is adding a new company OR clicking one of
                // several currently active ones: switch to ONLY this company.
                // Clear the current selection, select the target, then apply.
                this.selectedCompaniesIds.splice(0, this.selectedCompaniesIds.length);
                this._selectCompany(companyId, true);
                this.apply();
                this.dropdownState.close?.();
                return;
            }
            // "loginto" mode: let the parent run but first force single-select
            // by clearing any multi-company state beforehand.
            this.selectedCompaniesIds.splice(0, this.selectedCompaniesIds.length);
        }
        return super.switchCompany(mode, companyId);
    },

    /**
     * Override selectAll to be a no-op for restricted users.
     */
    selectAll() {
        if (session.single_company_restriction) {
            return; // Multi-select not permitted
        }
        return super.selectAll();
    },
});

// ---------------------------------------------------------------------------
// Patch SwitchCompanyMenu
// Expose the restriction flag to the template.
// ---------------------------------------------------------------------------

patch(SwitchCompanyMenu.prototype, {
    /**
     * Returns true when the current user is subject to the single-company
     * restriction.  Used by the patched XML template to hide the select-all
     * button.
     */
    get isSingleCompanyRestricted() {
        return Boolean(session.single_company_restriction);
    },
});
