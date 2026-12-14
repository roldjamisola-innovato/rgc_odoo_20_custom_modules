/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { AccountReportFilters } from "@account_reports/components/account_report/filters/filters";

/**
 * Context-aware variant name mapping.
 *
 * Key   = the currently selected variant name (= which report the user is on).
 * Value = map of original variant.name → display label.
 *         If a variant is NOT listed, it is hidden from the dropdown.
 */
const VARIANT_MAP = {
    "Customer Ledger": {
        "Customer Ledger":    "Customer Ledger",
        "Customer Statement": "Customer SOA",
        "Follow-Up Report":   "Follow-Up Report",
    },
    "Vendor Ledger": {
        "Vendor Ledger":      "Vendor Ledger",
        "Customer Statement": "Vendor Statement",
    },
};

patch(AccountReportFilters.prototype, {
    /**
     * Returns the display label for a variant inside the current report context.
     * Returns false if the variant should be hidden.
     *
     * @param {{ name: string }} variant
     * @returns {string|false}
     */
    getCustomVariantName(variant) {
        const selected = this.controller.options.available_variants?.find(
            (v) => v.id === this.controller.options.selected_variant_id
        );
        const ctx = selected?.name;

        // Customer Ledger or Vendor Ledger context → use strict map
        if (ctx && VARIANT_MAP[ctx]) {
            const label = VARIANT_MAP[ctx][variant.name];
            return label !== undefined ? label : false; // false = hide
        }

        // Partner Ledger (generic) context → rename ledger variants to Customer/Vendor
        const genericLedgers = ["Partner Ledger", "Customer Ledger", "Vendor Ledger"];
        return genericLedgers.includes(variant.name) ? "Customer/Vendor" : variant.name;
    },
});
