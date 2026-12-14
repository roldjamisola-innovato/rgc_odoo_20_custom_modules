# -*- coding: utf-8 -*-

import logging

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Backfill draft vendor bills created from PO with UoM Qty and Packaging UoM values."""
    move_line_model = env["account.move.line"].sudo()

    domain = [
        ("move_id.state", "=", "draft"),
        ("move_id.move_type", "in", ("in_invoice", "in_refund", "in_receipt")),
        ("display_type", "=", "product"),
        ("purchase_line_id", "!=", False),
    ]
    lines = move_line_model.search(domain)
    if not lines:
        return

    updated = 0
    for line in lines:
        vals = {}
        purchase_line = line.purchase_line_id
        po_uom = purchase_line.uom_id if purchase_line else False

        if po_uom and line.x_studio_product_packaging != po_uom:
            vals["x_studio_product_packaging"] = po_uom.id

        target_uom = po_uom or line.x_studio_product_packaging
        qty = line._packaging_qty_from_quantity(target_uom) if target_uom else float(line.quantity or 0.0)
        if line.x_studio_product_packaging_qty != qty:
            vals["x_studio_product_packaging_qty"] = qty

        if vals:
            line.write(vals)
            updated += 1

    _logger.info(
        "[custom_sales_order_package_computation_amount] Backfilled %s draft vendor bill lines.",
        updated,
    )
