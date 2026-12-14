# -*- coding: utf-8 -*-

from odoo import api, fields, models


class PurchaseRequisitionLine(models.Model):
    _inherit = "purchase.requisition.line"

    product_packaging_qty = fields.Float(
        string="Packaging Quantity",
        digits="Product Unit of Measure",
        compute="_compute_product_packaging_qty",
        inverse="_inverse_product_packaging_qty",
        store=True,
    )

    @api.depends("product_qty")
    def _compute_product_packaging_qty(self):
        for line in self:
            line.product_packaging_qty = line.product_qty

    def _inverse_product_packaging_qty(self):
        for line in self:
            line.product_qty = line.product_packaging_qty
