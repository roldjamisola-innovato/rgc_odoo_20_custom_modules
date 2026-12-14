# -*- coding: utf-8 -*-
# Part of Custom Addons.

import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = "account.move"

    x_matching_status = fields.Selection(
        selection=[
            ("matched", "Matched"),
            ("unmatched", "Unmatched"),
            ("adjusted", "Adjusted"),
            ("pending", "Pending Delivery"),
        ],
        string="Matching Status",
        compute="_compute_matching_status",
        store=True,
        readonly=True,
        copy=False,
        index=True,
        help=(
            "Matched          – Invoiced / billed qty equals delivered / received qty.\n"
            "Unmatched        – Discrepancy exists and no Credit Note covers it.\n"
            "Adjusted         – A Credit Note offsets the discrepancy.\n"
            "Pending Delivery – Invoice raised before delivery; DO is in the pipeline."
        ),
    )

    @api.depends(
        "state",
        "move_type",
        "payment_state",
        "reversal_move_ids",
        "reversal_move_ids.state",
        "invoice_line_ids.quantity",
        "invoice_line_ids.display_type",
        "invoice_line_ids.sale_line_ids.qty_invoiced",
        "invoice_line_ids.sale_line_ids.qty_delivered",
        "invoice_line_ids.sale_line_ids.product_id.type",
        "invoice_line_ids.purchase_line_id.qty_invoiced",
        "invoice_line_ids.purchase_line_id.qty_received",
        "invoice_line_ids.sale_line_ids.order_id.picking_ids.state",
        "invoice_line_ids.purchase_line_id.order_id.picking_ids.state",
    )
    def _compute_matching_status(self):
        for move in self:
            if move.move_type == "out_invoice":
                move.x_matching_status = self._matching_get_customer_invoice(move)
            elif move.move_type == "in_invoice":
                move.x_matching_status = self._matching_get_vendor_bill(move)
            else:
                move.x_matching_status = "matched"

    @api.model
    def _matching_get_customer_invoice(self, move):

        sale_lines = move.invoice_line_ids.mapped("sale_line_ids").filtered(
            lambda l: l.product_id.type != "service"
        )
        if not sale_lines:
            return "matched"

        total_invoiced = sum(sale_lines.mapped("qty_invoiced"))
        total_delivered = sum(sale_lines.mapped("qty_delivered"))

        if abs(total_invoiced - total_delivered) < 0.001:
            return "matched"

        sale_orders = sale_lines.mapped("order_id")
        open_pickings = sale_orders.mapped("picking_ids").filtered(
            lambda p: p.state not in ("done", "cancel")
        )
        if open_pickings:
            return "pending"

        active_reversals = move.reversal_move_ids.filtered(
            lambda r: r.state != "cancel" and r.move_type == "out_refund"
        )
        if active_reversals:
            return "adjusted"

        return "unmatched"

    @api.model
    def _matching_get_vendor_bill(self, move):

        purchase_lines = move.invoice_line_ids.mapped("purchase_line_id").filtered(bool)
        if not purchase_lines:
            return "matched"

        total_billed = sum(purchase_lines.mapped("qty_invoiced"))
        total_received = sum(purchase_lines.mapped("qty_received"))

        if abs(total_billed - total_received) < 0.001:
            return "matched"

        purchase_orders = purchase_lines.mapped("order_id")
        open_receipts = purchase_orders.mapped("picking_ids").filtered(
            lambda p: p.state not in ("done", "cancel")
        )
        if open_receipts:
            return "pending"

        active_reversals = move.reversal_move_ids.filtered(
            lambda r: r.state != "cancel" and r.move_type == "in_refund"
        )
        if active_reversals:
            return "adjusted"

        return "unmatched"

    @api.model
    def _cron_recalculate_matching_status(self):
        _logger.info("Starting automatic recalculation of Matching Status...")
        
        moves = self.search([
            ('move_type', 'in', ('out_invoice', 'in_invoice')),
            ('state', 'in', ('draft', 'posted'))
        ])
        
        if moves:
            self.env.add_to_compute(moves._fields['x_matching_status'], moves)
            self.env.flush_all()
            
        _logger.info("Automatic recalculation of Matching Status completed successfully.")