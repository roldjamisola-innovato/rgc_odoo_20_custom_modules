# -*- coding: utf-8 -*-

from odoo import api, fields, models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    @staticmethod
    def _is_customer_invoice_move(move):
        return bool(move and move.move_type in ("out_invoice", "out_refund", "out_receipt"))

    @staticmethod
    def _is_vendor_bill_move(move):
        return bool(move and move.move_type in ("in_invoice", "in_refund", "in_receipt"))

    x_studio_product_packaging_qty = fields.Float(
        string="UoM Qty",
        store=True,
        digits="Product Unit of Measure",
        help="Packaging/UoM quantity for invoice line calculation. "
             "Auto-filled from Sales/Purchase Order if available, or entered manually.",
    )

    x_studio_product_packaging = fields.Many2one(
        "uom.uom",
        string="Packaging / UoM",
        store=True,
        help="Product packaging UoM. Auto-filled from Sales/Purchase Order if available.",
    )

    @staticmethod
    def _is_bottle_name(name):
        return (name or "").strip().lower() == "bottle"

    def _get_uom_ratio(self, uom):
        """Return units of base product UoM per 1 `uom` (e.g. 24.0 for CASE vs BOTTLE)."""
        self.ensure_one()
        if not uom:
            return 1.0
        base_uom = self.product_id.uom_id if self.product_id else False
        if not base_uom or not base_uom.factor:
            return float(uom.factor or 1.0)
        return float(uom.factor / base_uom.factor)

    def _custom_invoice_qty_applies(self):
        self.ensure_one()
        move = self.move_id
        if not move or not (self._is_customer_invoice_move(move) or self._is_vendor_bill_move(move)):
            return False
        if self.display_type != "product":
            return False
        return True

    def _get_effective_invoice_qty(self):
        self.ensure_one()
        return float(getattr(self, "x_studio_product_packaging_qty", 0.0) or 0.0)

    @api.depends(
        "display_type",
        "move_id.move_type",
        "move_id.currency_id",
        "move_id.partner_id",
        "product_id",
        "product_uom_id",
        "product_uom_id.name",
        "sale_line_ids",
        "sale_line_ids.product_uom_qty",
        "sale_line_ids.product_uom_id",
        "sale_line_ids.product_uom_id.name",
        "quantity",
        "discount",
        "price_unit",
        "tax_ids",
        "x_studio_product_packaging_qty",
        "x_studio_product_packaging",
    )
    def _compute_totals(self):
        """Compute invoice line totals using UoM/packaging qty."""
        super()._compute_totals()

    @api.onchange("product_id")
    def _onchange_product_id_set_packaging(self):
        invoice_types = (
            "in_invoice", "in_refund", "in_receipt",
            "out_invoice", "out_refund", "out_receipt",
        )
        for line in self:
            if (
                line.display_type == "product"
                and line.product_id
                and line.move_id
                and line.move_id.move_type in invoice_types
            ):
                avail = line.product_id._get_available_uoms()
                first_uom = avail[:1] or line.product_uom_id or line.product_id.uom_id
                line.x_studio_product_packaging = first_uom or False
                line.x_studio_product_packaging_qty = 0.0

    def _get_vendor_bill_unit_cost(self):
        """Price per product base UoM for a vendor bill line, in the bill currency."""
        self.ensure_one()
        move = self.move_id
        product = self.product_id
        company = move.company_id or self.env.company
        date = move.invoice_date or fields.Date.context_today(self)

        seller = False
        if move.partner_id:
            seller = product._select_seller(
                partner_id=move.partner_id,
                quantity=self.quantity or self._get_uom_ratio(self.x_studio_product_packaging) or 1.0,
                date=date,
                uom_id=product.uom_id,
            )

        if seller:
            seller_uom = getattr(seller, "uom_id", False) or product.uom_id
            price = seller_uom._compute_price(seller.price, product.uom_id)
            currency = seller.currency_id
        else:
            price = product.standard_price
            currency = company.currency_id

        if move.currency_id and currency and currency != move.currency_id:
            price = currency._convert(price, move.currency_id, company, date)
        return price

    @api.onchange("x_studio_product_packaging")
    def _onchange_x_studio_product_packaging_set_price_unit(self):
        for line in self:
            if line.display_type == "product" and line.x_studio_product_packaging and line.product_id:
                ratio = line._get_uom_ratio(line.x_studio_product_packaging)
                if self._is_customer_invoice_move(line.move_id):
                    line.price_unit = ratio * line.product_id.list_price
                elif self._is_vendor_bill_move(line.move_id):
                    line.price_unit = ratio * line._get_vendor_bill_unit_cost()

    @api.onchange("x_studio_product_packaging_qty", "x_studio_product_packaging")
    def _onchange_packaging_qty(self):
        """Sync standard quantity and recompute totals."""
        for line in self:
            if line.display_type == "product":
                pkg = line.x_studio_product_packaging
                pkg_qty = float(line.x_studio_product_packaging_qty or 0.0)
                if pkg and line.product_uom_id:
                    line.quantity = pkg._compute_quantity(pkg_qty, line.product_uom_id, round=False)
                else:
                    ratio = line._get_uom_ratio(pkg)
                    line.quantity = pkg_qty * ratio

                if line._custom_invoice_qty_applies():
                    line._compute_totals()

    def _is_po_bill_line(self):
        self.ensure_one()
        return bool(
            self.display_type == "product"
            and self._is_vendor_bill_move(self.move_id)
            and self.purchase_line_id
        )

    def _packaging_qty_from_quantity(self, uom):
        """Convert the line quantity into the target packaging `uom`."""
        self.ensure_one()
        qty = float(self.quantity or 0.0)
        if uom and self.product_uom_id:
            return self.product_uom_id._compute_quantity(qty, uom, round=False)
        return qty

    def _fill_packaging_from_po(self, lines):
        """Auto-fill packaging UoM fields from PO line on vendor bills."""
        for line in lines:
            if not line._is_po_bill_line():
                continue

            po_line = line.purchase_line_id
            pkg_uom = po_line.uom_id if po_line else False

            line.x_studio_product_packaging = pkg_uom
            line.x_studio_product_packaging_qty = line._packaging_qty_from_quantity(pkg_uom)

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)

        self._fill_packaging_from_po(lines)

        impacted = lines.filtered(
            lambda l: l.display_type == "product"
            and l.move_id
            and (l._is_customer_invoice_move(l.move_id) or l._is_vendor_bill_move(l.move_id))
            and l._custom_invoice_qty_applies()
        )
        if impacted:
            impacted._compute_totals()
            moves = impacted.mapped("move_id")
            if moves:
                moves.invalidate_recordset(["tax_totals", "amount_total", "amount_untaxed", "amount_tax"])
                moves._compute_tax_totals()
        return lines

    def write(self, vals):
        res = super().write(vals)
        if "purchase_line_id" in vals:
            self._fill_packaging_from_po(self)
        elif "quantity" in vals and not {"x_studio_product_packaging_qty", "x_studio_product_packaging"}.intersection(vals.keys()):
            for line in self.filtered(lambda l: l._is_po_bill_line()):
                pkg_qty = line._packaging_qty_from_quantity(line.x_studio_product_packaging)
                if line.x_studio_product_packaging_qty != pkg_qty:
                    line.x_studio_product_packaging_qty = pkg_qty
        if {"x_studio_product_packaging_qty", "x_studio_product_packaging"}.intersection(vals.keys()):
            impacted = self.filtered(lambda l: l.display_type == "product" and l.move_id)
            if impacted:
                impacted._compute_totals()
        return res
