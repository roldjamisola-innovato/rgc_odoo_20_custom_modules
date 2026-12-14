# -*- coding: utf-8 -*-
from odoo import models

class StockPicking(models.Model):
    _inherit = "stock.picking"

    def _action_done(self):

        res = super(StockPicking, self)._action_done()
        
        moves_to_recompute = self.env['account.move']
        for picking in self:
            if picking.state == 'done':
                customer_invoices = picking.move_ids.sale_line_id.invoice_lines.move_id
                vendor_bills = picking.move_ids.purchase_line_id.invoice_lines.move_id
                
                moves_to_recompute |= (customer_invoices | vendor_bills)

        if moves_to_recompute:
            valid_moves = moves_to_recompute.filtered(lambda m: m.state in ('draft', 'posted'))
            if valid_moves:
                self.env.add_to_compute(valid_moves._fields['x_matching_status'], valid_moves)
                    
        return res