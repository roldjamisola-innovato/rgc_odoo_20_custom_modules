import logging
from odoo import models, api

# _logger = logging.getLogger(__name__)

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def read(self, fields=None, load='_classic_read'):
        if self and len(self) == 1:
            # company_name = self.company_id.name if self.company_id else "No Company"
            # so_status = self.state if self.state else "Unknown"
            
            # print("==================================================")
            # print(f"[Auto-Refresh Backend] read() triggered for SO ID: {self.id} | Company: {company_name} | Status: {so_status.upper()}")
            
            for line in self.order_line:
                if line.product_id and line.product_id.is_storable:
                    # old_forecast = line.free_qty_today
                    
                    line.invalidate_recordset([
                        'free_qty_today', 
                        'virtual_available_at_date', 
                        'qty_available_today'
                    ])
                    
                    # new_forecast = line.free_qty_today
                    
                    # print(f"   -> [Product: {line.product_id.name}] Old: {old_forecast} | New: {new_forecast}")
                    
                    # if old_forecast != new_forecast:
                    #     warning_msg = f"*** MISMATCH DETECTED *** [SO: {self.name} | Company: {company_name} | Status: {so_status.upper()}] Changed from {old_forecast} to {new_forecast}!"
                    #     print(warning_msg)
                    #     _logger.warning(warning_msg)
            
            # print("==================================================")

        return super().read(fields, load)


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def read(self, fields=None, load='_classic_read'):
        if self and len(self) == 1:
            # company_name = self.company_id.name if self.company_id else "No Company"
            # po_status = self.state if self.state else "Unknown"
            
            # print("==================================================")
            # print(f"[Auto-Refresh Backend] read() triggered for PO ID: {self.id} | Company: {company_name} | Status: {po_status.upper()}")
            
            for line in self.order_line:
                if line.product_id and line.product_id.is_storable:
                    # has_forecast_field = hasattr(line, 'free_qty_today')
                    # old_forecast = getattr(line, 'free_qty_today', 0.0) if has_forecast_field else 0.0
                    
                    line.invalidate_recordset()
                    
                    # new_forecast = getattr(line, 'free_qty_today', 0.0) if has_forecast_field else 0.0
                    
                    # if has_forecast_field:
                    #     print(f"   -> [Product: {line.product_id.name}] Old: {old_forecast} | New: {new_forecast}")
                    #     
                    #     if old_forecast != new_forecast:
                    #         warning_msg = f"*** MISMATCH DETECTED *** [PO: {self.name} | Company: {company_name} | Status: {po_status.upper()}] Changed from {old_forecast} to {new_forecast}!"
                    #         print(warning_msg)
                    #         _logger.warning(warning_msg)
                    # else:
                    #     print(f"   -> [Product: {line.product_id.name}] Cache cleared (Force Recomputed)")
            
            # print("==================================================")

        return super().read(fields, load)