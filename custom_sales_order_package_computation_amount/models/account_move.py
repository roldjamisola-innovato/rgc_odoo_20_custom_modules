# -*- coding: utf-8 -*-

from odoo import api, models


class AccountMove(models.Model):
    _inherit = "account.move"

    @staticmethod
    def _is_customer_invoice_move(move):
        return bool(move and move.move_type in ("out_invoice", "out_refund", "out_receipt"))

    @staticmethod
    def _is_vendor_bill_move(move):
        return bool(move and move.move_type in ("in_invoice", "in_refund", "in_receipt"))

    @api.depends("line_ids.x_studio_product_packaging_qty", "line_ids.x_studio_product_packaging")
    def _compute_tax_totals(self):
        """Override to add dependencies on UoM/packaging fields for tax totals recomputation."""
        return super()._compute_tax_totals()

    @staticmethod
    def _is_bottle_name(name):
        return (name or "").strip().lower() == "bottle"

    @staticmethod
    def _use_packaging_qty_for_invoice_line(line):
        move = getattr(line, "move_id", None)
        if not (AccountMove._is_customer_invoice_move(move) or AccountMove._is_vendor_bill_move(move)):
            return False
        if getattr(line, "display_type", None) != "product":
            return False
        return True

    @staticmethod
    def _get_effective_invoice_qty(line):
        pkg_qty = 0.0
        if "x_studio_product_packaging_qty" in line._fields:
            pkg_qty = float(getattr(line, "x_studio_product_packaging_qty") or 0.0)
        return pkg_qty

    def _prepare_product_base_line_for_taxes_computation(self, product_line):
        """Override invoice tax base quantity to use UoM/packaging qty."""
        base_line = super()._prepare_product_base_line_for_taxes_computation(product_line)

        if getattr(product_line, "display_type", None) != "product":
            return base_line

        if self._is_customer_invoice_move(self) or self._is_vendor_bill_move(self):
            if "x_studio_product_packaging_qty" in product_line._fields:
                quantity = self._get_effective_invoice_qty(product_line)
                if quantity:
                    base_line["quantity"] = quantity

            qty = base_line.get("quantity") or product_line.quantity or 0.0
            add_disc = float(getattr(product_line, "additional_discount", 0.0) or 0.0)
            if qty and add_disc:
                disc = float(getattr(product_line, "discount", 0.0) or 0.0)
                discounted_price = product_line.price_unit * (1 - disc / 100.0)
                base_line["price_unit"] = discounted_price - (add_disc / qty)
                base_line["discount"] = 0.0

        return base_line
