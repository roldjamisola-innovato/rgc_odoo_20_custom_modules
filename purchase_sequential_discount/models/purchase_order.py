import copy

from odoo import api, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def _seq_discount_applies(self):
        self.ensure_one()
        lines = self.order_line.filtered(lambda l: not l.display_type)
        return any(
            (l.seq_discount_input or l.additional_discount)
            for l in lines
        )

    @api.depends(
        'order_line.price_subtotal',
        'order_line.price_tax',
        'order_line.price_total',
        'order_line.seq_discount_input',
        'order_line.additional_discount',
        'company_id',
        'currency_id',
        'currency_rate',
    )
    def _amount_all(self):
        super()._amount_all()

        for order in self:
            if not order._seq_discount_applies():
                continue

            valid_lines = order.order_line.filtered(lambda l: not l.display_type)
            real_untaxed = sum(valid_lines.mapped('price_subtotal'))
            real_tax = sum(valid_lines.mapped('price_tax'))
            real_total = sum(valid_lines.mapped('price_total'))

            order.amount_untaxed = real_untaxed
            order.amount_tax = real_tax
            order.amount_total = real_total

            if order.currency_rate:
                order.amount_total_cc = order.company_currency_id.round(real_total / order.currency_rate)
            else:
                order.amount_total_cc = 0.0

    @api.depends_context('lang')
    @api.depends(
        'order_line.price_subtotal',
        'order_line.price_tax',
        'order_line.price_total',
        'order_line.seq_discount_input',
        'order_line.additional_discount',
        'currency_id',
        'company_id',
        'currency_rate',
    )
    def _compute_tax_totals(self):
        super()._compute_tax_totals()

        for order in self:
            if not order._seq_discount_applies() or not order.tax_totals:
                continue

            valid_lines = order.order_line.filtered(lambda l: not l.display_type)
            real_untaxed = sum(valid_lines.mapped('price_subtotal'))
            real_tax = sum(valid_lines.mapped('price_tax'))
            real_total = sum(valid_lines.mapped('price_total'))

            # Keep the exact schema produced by Odoo for the widget.
            new_totals = copy.deepcopy(dict(order.tax_totals))

            old_base = (new_totals.get('base_amount_currency') or 0.0)
            old_tax = (new_totals.get('tax_amount_currency') or 0.0)

            factor_base = (real_untaxed / old_base) if old_base else (0.0 if real_untaxed == 0.0 else 1.0)
            factor_tax = (real_tax / old_tax) if old_tax else (0.0 if real_tax == 0.0 else 1.0)

            rate = order.currency_rate or 0.0
            company_currency = order.company_currency_id
            if rate:
                real_untaxed_cc = company_currency.round(real_untaxed / rate)
                real_tax_cc = company_currency.round(real_tax / rate)
                real_total_cc = company_currency.round(real_total / rate)
            else:
                real_untaxed_cc = real_tax_cc = real_total_cc = 0.0

            new_totals.update({
                'base_amount_currency': real_untaxed,
                'base_amount': real_untaxed_cc,
                'tax_amount_currency': real_tax,
                'tax_amount': real_tax_cc,
                'total_amount_currency': real_total,
                'total_amount': real_total_cc,
            })

            subtotals = new_totals.get('subtotals')
            if isinstance(subtotals, list):
                for subtotal in subtotals:
                    if not isinstance(subtotal, dict):
                        continue

                    if isinstance(subtotal.get('base_amount_currency'), (int, float)):
                        subtotal['base_amount_currency'] *= factor_base
                    if isinstance(subtotal.get('base_amount'), (int, float)):
                        subtotal['base_amount'] *= factor_base
                    if isinstance(subtotal.get('tax_amount_currency'), (int, float)):
                        subtotal['tax_amount_currency'] *= factor_tax
                    if isinstance(subtotal.get('tax_amount'), (int, float)):
                        subtotal['tax_amount'] *= factor_tax

                    tax_groups = subtotal.get('tax_groups')
                    if not isinstance(tax_groups, list):
                        continue
                    for group in tax_groups:
                        if not isinstance(group, dict):
                            continue

                        for key in ('base_amount_currency', 'display_base_amount_currency'):
                            if isinstance(group.get(key), (int, float)):
                                group[key] *= factor_base
                        for key in ('base_amount', 'display_base_amount'):
                            if isinstance(group.get(key), (int, float)):
                                group[key] *= factor_base
                        for key in ('tax_amount_currency',):
                            if isinstance(group.get(key), (int, float)):
                                group[key] *= factor_tax
                        for key in ('tax_amount',):
                            if isinstance(group.get(key), (int, float)):
                                group[key] *= factor_tax

            new_totals.setdefault('subtotals', [])
            order.tax_totals = new_totals
