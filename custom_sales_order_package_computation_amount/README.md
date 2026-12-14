# Sales Order Line Subtotal: Packaging-based

## What this module does

This addon changes how **Sales Order Line** amounts are computed *only in the Sales app*.

### Default Odoo logic
When the selected packaging is **BOTTLE** (or when no packaging is selected), Odoo computes the line subtotal using:

- `product_uom_qty × price_unit`

then applies:

- discount
- taxes
- currency rounding

### New logic
When the selected packaging (`product_packaging_id`) is set and its name is **not** **BOTTLE**, the base quantity used for the subtotal becomes the packaging-based quantity:

- `packaging_qty × price_unit`

Where `packaging_qty` is taken from:

1. `sale.order.line.product_packaging_qty` (if present in your database as a custom field), otherwise
2. `sale.order.line.product_packaging_id.qty` (standard Odoo packaging units per package)

Discount, taxes, and rounding still use Odoo's standard tax engine.

## Where the code is

- Model override: `models/sale_order_line.py`

## Important scope note

This addon only changes computed totals on `sale.order.line` (Sales Orders). It does **not** change invoice or accounting computations.

The Sales Order totals widget follows Odoo's standard behavior (it reflects the sum/taxes of the order lines).
