# -*- coding: utf-8 -*-

from odoo import api, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _custom_subtotal_applies(self):
        self.ensure_one()
        return not bool(self.display_type)

    def _get_effective_qty(self):
        self.ensure_one()
        return float(self.product_uom_qty or 0.0)

    @api.onchange("product_uom_id")
    def _onchange_product_uom_id_keep_qty(self):
        """Keep ordered UoM quantity unchanged when switching packaging UoM and scale price_unit."""
        saved_qty = {(line.id or id(line)): line.product_uom_qty for line in self}
        parent = getattr(super(SaleOrderLine, self), "_onchange_product_uom_id", None)
        result = parent() if parent else None

        for line in self:
            key = line.id or id(line)
            if saved_qty.get(key):
                line.product_uom_qty = saved_qty[key]
            if line.product_id and line.product_uom_id and line.product_id.uom_id:
                base_factor = line.product_id.uom_id.factor or 1.0
                ratio = line.product_uom_id.factor / base_factor
                line.price_unit = line.product_id.list_price * ratio

        return result

    def _prepare_invoice_line(self, **optional_values):
        self.ensure_one()
        res = super()._prepare_invoice_line(**optional_values)
        if not isinstance(res, dict) or not self._custom_subtotal_applies():
            return res

        aml_model = self.env["account.move.line"]

        if "x_studio_product_packaging_qty" in aml_model._fields:
            res["x_studio_product_packaging_qty"] = float(self.product_uom_qty or 0.0)

        if "x_studio_product_packaging" in aml_model._fields and self.product_uom_id:
            res["x_studio_product_packaging"] = self.product_uom_id.id

        if "seq_discount_input" in aml_model._fields and "seq_discount_input" in self._fields:
            res["seq_discount_input"] = self.seq_discount_input or False

        return res
