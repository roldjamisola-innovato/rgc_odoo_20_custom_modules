from odoo import _, models
from odoo.exceptions import UserError

class StagingCleanupWizard(models.TransientModel):
    _name = 'staging.cleanup.wizard'
    _description = 'Staging Cleanup Wizard'

    def action_cleanup_moves(self):
        self.ensure_one()
        self._cleanup_account_moves()
        self._cleanup_stock_moves()
        self._cleanup_sales_and_purchases()

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Cleanup completed'),
                'message': _('All account moves and stock moves have been deleted successfully.'),
                'type': 'success',
                'sticky': False,
            },
        }

    def _cleanup_account_moves(self):
        company = self.env.company.sudo()
        company.write({
            'fiscalyear_lock_date': False,
            'tax_lock_date': False,
        })

        try:
            self.env.cr.execute("DELETE FROM account_partial_reconcile")
            self.env.cr.execute("DELETE FROM account_full_reconcile")

            if 'account.payment' in self.env:
                self.env.cr.execute("DELETE FROM account_payment")

            self.env.cr.execute("DELETE FROM account_move_line")

            self.env.cr.execute("DELETE FROM account_move")

        except Exception as exc:
            raise UserError(
                _('Account move cleanup failed.\n\nDetails: %s') % exc
            ) from exc

    def _cleanup_stock_moves(self):
        try:
            if 'stock.valuation.layer' in self.env:
                self.env.cr.execute("DELETE FROM stock_valuation_layer CASCADE")

            if 'stock.scrap' in self.env:
                self.env.cr.execute("DELETE FROM stock_scrap CASCADE")
            
            self.env.cr.execute("DELETE FROM stock_move_line CASCADE")
            self.env.cr.execute("DELETE FROM stock_move CASCADE")

            if 'stock.picking' in self.env:
                self.env.cr.execute("DELETE FROM stock_picking CASCADE")

            if 'procurement.group' in self.env:
                self.env.cr.execute("DELETE FROM procurement_group CASCADE")

            if 'stock.quant.package' in self.env:
                self.env.cr.execute("DELETE FROM stock_quant_package CASCADE")
            if 'stock.picking.batch' in self.env:
                self.env.cr.execute("DELETE FROM stock_picking_batch CASCADE")

            self.env.cr.execute("DELETE FROM stock_quant CASCADE")

            if 'stock.lot' in self.env:
                self.env.cr.execute("DELETE FROM stock_lot CASCADE")
                
        except Exception as exc:
            raise UserError(
                _('Stock and picking cleanup failed.\n\nDetails: %s') % exc
            ) from exc
        
    def _cleanup_sales_and_purchases(self):
        try:
            if 'sale.order' in self.env:
                self.env.cr.execute("DELETE FROM sale_order_line")
                self.env.cr.execute("DELETE FROM sale_order")

            if 'purchase.order' in self.env:
                self.env.cr.execute("DELETE FROM purchase_order_line")
                self.env.cr.execute("DELETE FROM purchase_order")
                
        except Exception as exc:
            raise UserError(
                _('Sales and Purchase Orders cleanup failed.\n\nDetails: %s') % exc
            ) from exc