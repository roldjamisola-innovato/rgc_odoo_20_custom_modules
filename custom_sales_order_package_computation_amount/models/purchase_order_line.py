# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.tools.float_utils import float_round


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    price_unit = fields.Float(
        digits="Product Price",
    )

    def _get_uom_ratio(self):
        """Return base units per 1 selected `uom_id` (e.g. 24.0 for CASE vs BOTTLE)."""
        self.ensure_one()
        if not self.uom_id or not self.product_id or not self.product_id.uom_id:
            return 1.0
        base_factor = self.product_id.uom_id.factor or 1.0
        return float(self.uom_id.factor / base_factor)

    @api.depends("product_qty", "uom_id", "company_id", "order_id.partner_id", "order_id.requisition_id")
    def _compute_price_unit_and_date_planned_and_name(self):
        """Preserve RGC pricing priority on PO lines using unified Odoo 20 UoM:
        1. Template being applied (from_purchase_requisition) -> skip; prices set positionally.
        2. Saved line with unchanged uom_id -> restore DB price (user edits persist, including 0).
        3. Purchase agreement on order -> match by product + uom_id + product_qty.
        4. Otherwise -> vendor pricelist price scaled to selected uom_id.
        """
        super()._compute_price_unit_and_date_planned_and_name()

        if self.env.context.get("from_purchase_requisition"):
            return

        for line in self.filtered(lambda l: l.product_id and l.uom_id):
            origin_uom = line._origin.uom_id
            if line._origin.id and line.uom_id == origin_uom:
                line.price_unit = line._origin.price_unit
                continue

            req_price = None
            requisition = line.order_id.requisition_id
            if requisition:
                req_line = requisition.line_ids.filtered(
                    lambda rl: rl.product_id == line.product_id
                    and rl.uom_id == line.uom_id
                    and rl.product_qty == line.product_qty
                )[:1]
                if req_line:
                    req_price = req_line.price_unit

            if req_price is not None:
                line.price_unit = req_price
            else:
                unit_price = line.product_id.standard_price
                seller_uom = line.product_id.uom_id
                if line.order_id.partner_id:
                    commercial = line.order_id.partner_id.commercial_partner_id
                    seller = self.env["product.supplierinfo"].search([
                        ("product_tmpl_id", "=", line.product_id.product_tmpl_id.id),
                        ("partner_id", "child_of", commercial.ids),
                    ], limit=1)
                    if seller:
                        unit_price = seller.price
                        seller_uom = getattr(seller, "uom_id", False) or line.product_id.uom_id
                if seller_uom and line.uom_id and seller_uom != line.uom_id:
                    line.price_unit = seller_uom._compute_price(unit_price, line.uom_id)
                else:
                    line.price_unit = unit_price

    @api.onchange("product_qty", "uom_id")
    def _onchange_quantity(self):
        saved_price = {(line.id or id(line)): line.price_unit for line in self}
        parent = getattr(super(PurchaseOrderLine, self), "_onchange_quantity", None)
        result = parent() if parent else None
        for line in self:
            if line._origin.id and line.uom_id == line._origin.uom_id:
                price = saved_price.get(line.id or id(line))
                if price is not None:
                    line.price_unit = price
        return result

    @api.model_create_multi
    def create(self, vals_list):
        explicit_prices = [
            (vals["price_unit"], True) if "price_unit" in vals else (None, False)
            for vals in vals_list
        ]
        records = super().create(vals_list)
        for i, record in enumerate(records):
            price, was_explicit = explicit_prices[i]
            if was_explicit and price is not None and record.price_unit != price:
                record.write({"price_unit": price})
        return records

    def _get_effective_qty(self):
        self.ensure_one()
        return float(self.product_qty or 0.0)

    def _prepare_account_move_line(self, move=False):
        """Re-map line taxes through vendor's actual fiscal position (with EWT)."""
        vals = super()._prepare_account_move_line(move=move)

        partner = self.order_id.partner_id.commercial_partner_id
        vendor_fp = partner.property_account_position_id
        po_fp = self.order_id.fiscal_position_id

        if vendor_fp and po_fp and vendor_fp != po_fp and self.product_id:
            base_taxes = self.product_id.supplier_taxes_id.filtered(
                lambda t: t.company_id == self.company_id
            )
            if base_taxes:
                mapped_taxes = vendor_fp.map_tax(base_taxes)
                vals["tax_ids"] = [fields.Command.set(mapped_taxes.ids)]

        return vals

    def _get_unit_price_in_product_uom(self):
        """Convert UoM-based price_unit and discounts into effective price per selected uom_id."""
        self.ensure_one()
        price_unit = self.price_unit

        if self.discount:
            price_unit = price_unit * (1.0 - (self.discount / 100.0))

        add_disc = float(getattr(self, "additional_discount", 0.0) or 0.0)
        if add_disc:
            eff_qty = self._get_effective_qty()
            if eff_qty:
                price_unit -= (add_disc / eff_qty)

        return price_unit

    def _get_gross_price_unit(self):
        """Return per-base-UoM price for bill valuation / reconciliation."""
        self.ensure_one()
        price_unit = self._get_unit_price_in_product_uom()
        if self.tax_ids:
            qty = self.product_qty or 1
            price_unit = self.tax_ids.compute_all(
                price_unit,
                currency=self.order_id.currency_id,
                quantity=qty,
                rounding_method="round_globally",
            )["total_void"]
            price_unit = price_unit / qty
        if self.uom_id and self.product_id.uom_id and self.uom_id.id != self.product_id.uom_id.id:
            price_unit *= self.product_id.uom_id.factor / self.uom_id.factor
        return price_unit

    def _get_stock_move_price_unit(self, at_date=False):
        """Return per-base-UoM cost in company currency for Receipts, SVL & Landed Cost."""
        self.ensure_one()
        if not at_date:
            at_date = fields.Date.today()
        order = self.order_id
        price_unit = self._get_unit_price_in_product_uom()
        price_unit_prec = self.env["decimal.precision"].precision_get("Product Price")
        if self.tax_ids:
            qty = self.product_qty or 1
            price_unit = self.tax_ids.compute_all(
                price_unit,
                currency=order.currency_id,
                quantity=qty,
                product=self.product_id,
                partner=order.partner_id,
                rounding_method="round_globally",
            )["total_void"]
            price_unit = price_unit / qty
        if self.uom_id and self.product_id.uom_id and self.uom_id.id != self.product_id.uom_id.id:
            price_unit /= self.uom_id.factor
            price_unit *= self.product_id.uom_id.factor
        if order.currency_id != order.company_id.currency_id:
            price_unit = order.currency_id._convert(
                price_unit,
                order.company_id.currency_id,
                self.company_id,
                at_date,
                round=False,
            )
        return float_round(price_unit, precision_digits=price_unit_prec)
