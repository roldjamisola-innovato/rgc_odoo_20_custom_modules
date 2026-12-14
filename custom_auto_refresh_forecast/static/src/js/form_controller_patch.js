/** @odoo-module **/

import { FormController } from "@web/views/form/form_controller";
import { patch } from "@web/core/utils/patch";
import { onMounted, onWillUnmount } from "@odoo/owl";

patch(FormController.prototype, {
    setup() {
        super.setup(...arguments);
        
        // Only apply the auto-refresh logic to Sale Orders and Purchase Orders
        const targetModels = ['sale.order', 'purchase.order'];
        
        // console.log(`[Auto-Refresh] Setup called for model: ${this.props.resModel}`);

        if (targetModels.includes(this.props.resModel)) {
            onMounted(() => {
                // console.log(`[Auto-Refresh] Component mounted for ${this.props.resModel}. Starting interval...`);
                
                // Trigger cache invalidation on initial load to fetch correct stock forecast
                const root = this.model.root;
                if (root && !root.isNew && !root.dirty) {
                    root.load();
                }
                
                // Commented out: Auto-refresh every 5 seconds
                // this._autoRefreshInterval = setInterval(() => {
                //     const root = this.model.root;
                //     
                //     console.log("[Auto-Refresh] ---------------------------------");
                //     
                //     if (!root) {
                //         console.log("[Auto-Refresh] ERROR: Root is missing.");
                //         return;
                //     }
                //
                //     // Sa Odoo 18, ang property ay 'dirty', hindi 'isDirty()' function
                //     const isNew = root.isNew;
                //     const isDirty = root.dirty; 
                //
                //     console.log(`[Auto-Refresh] Status -> isNew: ${isNew}, dirty: ${isDirty}`);
                //
                //     // Safety checks:
                //     // 1. root exists
                //     // 2. !isNew -> Huwag i-refresh kapag 'New' record
                //     // 3. !isDirty -> Huwag i-refresh kapag may tina-type ang user (unsaved changes)
                //     if (root && !isNew && !isDirty) {
                //         console.log("[Auto-Refresh] All checks passed! Executing root.load()...");
                //         root.load(); 
                //     } else {
                //         console.log("[Auto-Refresh] Refresh SKIPPED dahil nagta-type ang user o bago ang record.");
                //     }
                // }, 5000); // 5000 ms = 5 seconds
            });

            onWillUnmount(() => {
                // if (this._autoRefreshInterval) {
                //     console.log(`[Auto-Refresh] Component unmounting. Clearing interval for ${this.props.resModel}.`);
                //     clearInterval(this._autoRefreshInterval);
                // }
            });
        }
    }
});