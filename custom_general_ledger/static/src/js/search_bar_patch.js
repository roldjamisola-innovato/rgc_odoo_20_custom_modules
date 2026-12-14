/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { AccountReportSearchBar } from "@account_reports/components/account_report/search_bar/search_bar";

patch(AccountReportSearchBar.prototype, {
    search() {
        const query = this.searchText.el.value.trim().toLowerCase();
        const linesIDsMatched = [];

        if (query.length) {
            const communicationIndex = (this.controller.options.columns || []).findIndex(
                (column) => column.expression_label === "communication"
            );

            for (const line of this.controller.lines) {
                const lineName = (line.name || "").trim().toLowerCase();
                const communication = communicationIndex === -1
                    ? ""
                    : (line.columns?.[communicationIndex]?.name || "").trim().toLowerCase();

                if (lineName.indexOf(query) !== -1 || communication.indexOf(query) !== -1) {
                    linesIDsMatched.push(line.id);
                }
            }
            this.controller.lines_searched = linesIDsMatched;
            this.controller.updateOption("filter_search_bar", query);
        } else {
            delete this.controller.lines_searched;
            this.controller.deleteOption("filter_search_bar");
        }
    },
});
