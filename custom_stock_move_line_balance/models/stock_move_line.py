from odoo import api, fields, models

class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    quantity = fields.Float(aggregator=False)
    starting_balance = fields.Float(
        string="Starting Balance",
        compute="_compute_location_balances",
        store=True,
        compute_sudo=True,
        aggregator=False,
    )
    new_balance = fields.Float(
        string="Ending Balance",
        compute="_compute_location_balances",
        store=True,
        compute_sudo=True,
        aggregator=False,
    )

    @api.depends(
        "state",
        "date",
        "quantity",
        "product_id",
        "company_id",
        "location_id",
        "location_dest_id",
    )
    def _compute_location_balances(self):
        def _get_location_context(line):
            src_internal = line.location_id.usage == "internal"
            dst_internal = line.location_dest_id.usage == "internal"

            # Outgoing from internal stock
            if src_internal and not dst_internal:
                return line.location_id.id, -1.0
            # Incoming to internal stock
            if not src_internal and dst_internal:
                return line.location_dest_id.id, 1.0
            # Internal transfer: keep source as running-balance context
            if src_internal and dst_internal:
                return line.location_id.id, -1.0

            return False, 0.0

        for line in self:
            if line.state != "done" or not line.product_id:
                line.starting_balance = 0.0
                line.new_balance = 0.0

        done_lines = self.filtered(lambda l: l.state == "done" and l.product_id)
        if not done_lines:
            return

        for line in done_lines:
            location_id, sign = _get_location_context(line)
            if not location_id:
                line.starting_balance = 0.0
                line.new_balance = 0.0
                continue

            # --- PERFORMANCE ENHANCEMENT START ---
            # Gagamitin ang base domain para sa past records
            base_domain = [
                ('product_id', '=', line.product_id.id),
                ('state', '=', 'done'),
                ('company_id', '=', line.company_id.id),
                '|', ('date', '<', line.date), 
                     '&', ('date', '=', line.date), ('id', '<', line.id)
            ]
            
            # Hatiin natin ang domain sa Incoming at Outgoing
            incoming_domain = base_domain + [('location_dest_id', '=', location_id)]
            outgoing_domain = base_domain + [('location_id', '=', location_id)]
            
            # Gagamit tayo ng search_read para 'quantity' number lang ang hatakin niya from database, 
            # sobrang bilis nito at hindi uubusin ang server memory
            incoming_qty = sum(res['quantity'] for res in self.env['stock.move.line'].search_read(incoming_domain, ['quantity']))
            outgoing_qty = sum(res['quantity'] for res in self.env['stock.move.line'].search_read(outgoing_domain, ['quantity']))
            # --- PERFORMANCE ENHANCEMENT END ---
            
            starting_balance = incoming_qty - outgoing_qty
            current_qty = line.quantity or 0.0
            
            line.starting_balance = starting_balance
            line.new_balance = starting_balance + (sign * current_qty)