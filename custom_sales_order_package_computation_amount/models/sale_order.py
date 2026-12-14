# -*- coding: utf-8 -*-
"""Patch sale.order `tax_totals` so the footer matches line Amounts."""

import copy

from odoo import api, models
from odoo.tools.misc import formatLang


class SaleOrder(models.Model):
    _inherit = "sale.order"

    @api.depends(
        "order_line.price_subtotal",
        "order_line.price_tax",
        "order_line.price_total",
        "order_line.product_uom_qty",
        "order_line.product_uom_id",
        "order_line.product_uom_id.name",
    )
    def _compute_tax_totals(self):
        """Ensure tax_totals dict matches the sum of line amounts."""
        super()._compute_tax_totals()

        for order in self:
            custom_lines = order.order_line.filtered(lambda l: l._custom_subtotal_applies())
            if not custom_lines or not order.tax_totals:
                continue

            valid_lines = order.order_line.filtered(lambda l: not l.display_type)
            real_untaxed = sum(valid_lines.mapped("price_subtotal"))
            real_tax = sum(valid_lines.mapped("price_tax"))
            real_total = real_untaxed + real_tax

            new_totals = copy.deepcopy(dict(order.tax_totals))
            old_tax_amount = new_totals.get("amount_tax", 0.0) or 0.0

            new_totals["amount_untaxed"] = real_untaxed
            new_totals["amount_total"] = real_total
            new_totals["amount_tax"] = real_tax

            currency = order.currency_id
            new_totals["formatted_amount_total"] = formatLang(order.env, real_total, currency_obj=currency)
            new_totals["formatted_amount_untaxed"] = formatLang(order.env, real_untaxed, currency_obj=currency)
            new_totals["formatted_amount_tax"] = formatLang(order.env, real_tax, currency_obj=currency)

            subtotals = new_totals.get("subtotals")
            if isinstance(subtotals, list):
                for sub in subtotals:
                    if not isinstance(sub, dict):
                        continue
                    if "amount" in sub:
                        sub["amount"] = real_untaxed
                    if "formatted_amount" in sub:
                        sub["formatted_amount"] = formatLang(order.env, real_untaxed, currency_obj=currency)

            if old_tax_amount and old_tax_amount != 0:
                ratio = real_tax / old_tax_amount
            elif real_tax == 0:
                ratio = 0.0
            else:
                ratio = 1.0

            groups_by_subtotal = new_totals.get("groups_by_subtotal")
            if isinstance(groups_by_subtotal, dict):
                for _, groups in groups_by_subtotal.items():
                    if not isinstance(groups, list):
                        continue
                    for group in groups:
                        if not isinstance(group, dict):
                            continue
                        if isinstance(group.get("tax_group_amount"), (int, float)):
                            group["tax_group_amount"] = group["tax_group_amount"] * ratio
                            if "formatted_tax_group_amount" in group:
                                group["formatted_tax_group_amount"] = formatLang(
                                    order.env, group["tax_group_amount"], currency_obj=currency
                                )
                        if isinstance(group.get("tax_group_base_amount"), (int, float)):
                            group["tax_group_base_amount"] = group["tax_group_base_amount"] * ratio
                            if "formatted_tax_group_base_amount" in group:
                                group["formatted_tax_group_base_amount"] = formatLang(
                                    order.env, group["tax_group_base_amount"], currency_obj=currency
                                )

            new_totals.setdefault("subtotals_order", [])
            new_totals.setdefault("groups_by_subtotal", groups_by_subtotal if isinstance(groups_by_subtotal, dict) else {})
            new_totals.setdefault(
                "tax_groups",
                new_totals.get("tax_groups") if isinstance(new_totals.get("tax_groups"), list) else [],
            )

            order.tax_totals = new_totals

    @api.depends(
        "order_line.price_subtotal",
        "order_line.price_tax",
        "order_line.price_total",
        "order_line.product_uom_qty",
        "order_line.product_uom_id",
        "order_line.product_uom_id.name",
    )
    def _compute_tax_totals_json(self):
        parent = getattr(super(), "_compute_tax_totals_json", None)
        if parent:
            parent()
