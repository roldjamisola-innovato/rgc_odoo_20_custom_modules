/** @odoo-module **/

/**
 * Patch BankRecKanbanController.getOne2ManyColumns() to rename the hardcoded
 * "Partner" column label to "Customer / Vendor" in the bank reconciliation
 * transaction lines table (Account / Date / Partner / Debit / Credit header row).
 *
 * The column label originates from:
 *   account_accountant/static/src/components/bank_reconciliation/kanban.js
 *   BankRecKanbanController.getOne2ManyColumns()
 *   → ["partner", _t("Partner")]
 *
 * We patch the method to replace that entry after the super call so all other
 * column logic (analytic, taxes, currency, debit/credit) remains untouched.
 */

import { BankRecKanbanController } from "@account_accountant/components/bank_reconciliation/kanban";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";

patch(BankRecKanbanController.prototype, {
    getOne2ManyColumns() {
        const columns = super.getOne2ManyColumns(...arguments);
        // Replace the "Partner" label with "Customer / Vendor" wherever it appears
        for (const col of columns) {
            if (col[0] === "partner") {
                col[1] = _t("Customer / Vendor");
            }
        }
        return columns;
    },
});
