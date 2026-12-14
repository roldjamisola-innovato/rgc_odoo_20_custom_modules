/** @odoo-module */

/**
 * RGC Custom – Bank Rec Cheque Matching
 * ======================================
 * Patches ``BankRecKanbanController`` to add cheque-number filter support
 * to the "Match Existing Entries" outstanding-AML panel.
 *
 * Architecture
 * ------------
 * 1. ``chequeFilter`` reactive state:  { input, applied }
 *    - ``input``   – the raw string the user is currently typing.
 *    - ``applied`` – the committed value that actually narrows the domain.
 *    Separating the two prevents a list remount on every keystroke; the
 *    embedded view only re-renders when ``applied`` changes.
 *
 * 2. Four event handlers wired to the XML filter bar:
 *    - ``onChequeInput``      – sync ``input`` on every keystroke
 *    - ``onChequeKeyDown``    – apply on Enter key
 *    - ``onApplyChequeFilter``– commit ``input`` → ``applied``
 *    - ``onClearChequeFilter`` – reset both fields
 *
 * 3. ``notebookAmlsListViewProps`` override:
 *    When ``applied`` is non-empty, injects an OR condition targeting both
 *      ['payment_id.rgc_cheque_number', 'ilike', applied]
 *      ['move_id.rgc_cheque_number',    'ilike', applied]
 *    into the domain before returning props to the embedded list view.
 *    When ``applied`` is empty the method is a pure pass-through with zero
 *    overhead (native partner/amount matching is fully restored).
 *
 * Performance
 * -----------
 * The domain condition is served by the partial index
 * ``account_payment_rgc_cheque_number_idx`` created in
 * ``models/account_bank_rec.py``.  Non-cheque payments (MAYA, credit card)
 * are excluded from the index so it stays compact.
 */

import { BankRecKanbanController } from "@account_accountant/components/bank_reconciliation/kanban";
import { patch } from "@web/core/utils/patch";
import { useState } from "@odoo/owl";

patch(BankRecKanbanController.prototype, {

    // ─── lifecycle ─────────────────────────────────────────────────────────

    setup() {
        super.setup(...arguments);

        /**
         * Reactive state for the Cheque # filter.
         *  - ``input``   raw value in the text box (updated on every keystroke)
         *  - ``applied`` committed value that triggers a domain update + remount
         * @type {{ input: string, applied: string }}
         */
        this.chequeFilter = useState({ input: "", applied: "" });
    },

    // ─── event handlers ─────────────────────────────────────────────────

    /**
     * Sync the visible text box into reactive state on each keystroke.
     * Does NOT trigger a domain update until the user explicitly applies.
     * @param {InputEvent} ev
     */
    onChequeInput(ev) {
        this.chequeFilter.input = ev.target.value;
    },

    /**
     * Apply the filter when the user presses Enter inside the text box.
     * @param {KeyboardEvent} ev
     */
    onChequeKeyDown(ev) {
        if (ev.key === "Enter") {
            ev.preventDefault();
            this.onApplyChequeFilter();
        }
    },

    /**
     * Commit ``input`` → ``applied``.
     * Changing ``applied`` updates the t-key on <BankRecViewEmbedder>
     * (via bank_rec_patch.xml Patch 2), forcing a full remount of the
     * embedded outstanding-AML list with the new narrowed domain.
     */
    onApplyChequeFilter() {
        this.chequeFilter.applied = this.chequeFilter.input.trim();
    },

    /**
     * Clear both fields and restore the native (unfiltered) matching list.
     * Resetting ``applied`` reverts the t-key, triggering a remount without
     * the cheque-number condition.
     */
    onClearChequeFilter() {
        this.chequeFilter.input = "";
        this.chequeFilter.applied = "";
    },

    // ─── domain injection ─────────────────────────────────────────────

    /**
     * Override ``notebookAmlsListViewProps`` to conditionally narrow the
     * outstanding-AML domain to a specific cheque / check number.
     *
     * Behaviour
     * ---------
     *  chequeFilter.applied = ""        → native domain, unchanged
     *  chequeFilter.applied = "CHQ-001" → native domain AND (
     *                                       payment_id.rgc_cheque_number ilike "CHQ-001"
     *                                       OR move_id.rgc_cheque_number ilike "CHQ-001" )
     *
     * The OR condition traverses:
     *   account.move.line → payment_id (account.payment) → rgc_cheque_number
     *   account.move.line → move_id    (account.move)    → rgc_cheque_number
     *
     * This matches both registered payments ("In Payment" records) AND open
     * invoices / vendor bills that carry a cheque number but have no payment yet.
     *
     * @returns {Object} View props for BankRecViewEmbedder
     */
    notebookAmlsListViewProps() {
        const props = super.notebookAmlsListViewProps(...arguments);

        const chequeNumber = this.chequeFilter.applied;
        if (!chequeNumber) {
            // Fallback – no filter active: return native props unchanged.
            return props;
        }

        // Narrow the domain with an OR across payment and journal entry cheque fields.
        props.domain = [
            ...props.domain,
            "|",
            ["payment_id.rgc_cheque_number", "ilike", chequeNumber],
            ["move_id.rgc_cheque_number", "ilike", chequeNumber],
        ];

        return props;
    },
});
