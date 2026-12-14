
from odoo import api, fields, models

class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    seq_discount_input = fields.Char("Sequential Discount")
    effective_discount = fields.Float(
        "Effective Discount",
        compute="_compute_effective_discount",
        store=True,
        readonly=True,
    )
    additional_discount = fields.Float(
        string="Additional-Discount (Amount)",
        default=0.0
    )

    @api.depends("seq_discount_input")
    @api.onchange("seq_discount_input")
    def _compute_effective_discount(self):
        for line in self:
            if line.seq_discount_input:
                try:
                    discounts = [float(d.strip()) / 100 for d in line.seq_discount_input.split('+')]
                    factor = 1.0
                    for d in discounts:
                        factor *= (1 - d)
                    eff_discount = round((1 - factor) * 100, 2)
                    line.effective_discount = eff_discount
                    line.discount = eff_discount
                except Exception:
                    line.effective_discount = 0.0
                    line.discount = 0.0
            else:
                line.effective_discount = 0.0
                line.discount = 0.0

    def _prepare_base_line_for_taxes_computation(self):
        base_line = super()._prepare_base_line_for_taxes_computation()
        qty = self.quantity or 0.0

        if qty and self.additional_discount:
            discounted_unit_price = self.price_unit * (1 - (self.discount or 0.0) / 100.0)
            base_line.update({
                'price_unit': discounted_unit_price - (self.additional_discount / qty),
                'discount': 0.0,
            })
        return base_line
    
    @api.onchange('additional_discount')
    def _onchange_additional_discount(self):
        self._compute_totals()