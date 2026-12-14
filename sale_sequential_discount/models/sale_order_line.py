
from odoo import api, fields, models

class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    seq_discount_input = fields.Char("Sequential Discount")
    effective_discount = fields.Float(
        "Effective Discount",
        compute="_compute_effective_discount",
        store=True,
        readonly=True,
    )

    @api.model
    def _calc_effective_discount(self, seq_discount_input):
        """Return effective discount percent from a string like '10+5+2'."""
        if not seq_discount_input:
            return 0.0

        parts = [p.strip() for p in (seq_discount_input or "").split("+") if p.strip()]
        if not parts:
            return 0.0

        factor = 1.0
        for part in parts:
            value = float(part)
            if value < 0.0 or value > 100.0:
                raise ValueError("Sequential discount values must be between 0 and 100")
            factor *= (1.0 - (value / 100.0))
        return round((1.0 - factor) * 100.0, 2)

    @api.depends("seq_discount_input")
    def _compute_effective_discount(self):
        for line in self:
            try:
                line.effective_discount = line._calc_effective_discount(line.seq_discount_input)
            except Exception:
                line.effective_discount = 0.0

    @api.onchange("seq_discount_input")
    def _onchange_seq_discount_input(self):
        for line in self:
            if line.seq_discount_input:
                try:
                    eff_discount = line._calc_effective_discount(line.seq_discount_input)
                    line.effective_discount = eff_discount
                    line.discount = eff_discount
                except Exception:
                    line.effective_discount = 0.0
                    line.discount = 0.0
            else:
                line.effective_discount = 0.0
                line.discount = 0.0

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if "seq_discount_input" in vals:
                try:
                    eff = self._calc_effective_discount(vals.get("seq_discount_input"))
                except Exception:
                    eff = 0.0
                vals["discount"] = eff
        return super().create(vals_list)

    def write(self, vals):
        if self.env.context.get("skip_seq_discount"):
            return super().write(vals)

        res = super().write(vals)

        # Re-apply the effective discount on save to prevent other computes/onchanges
        # from resetting the standard discount field.
        if "seq_discount_input" in vals or any(line.seq_discount_input for line in self):
            for line in self:
                if line.seq_discount_input:
                    try:
                        eff = line._calc_effective_discount(line.seq_discount_input)
                    except Exception:
                        eff = 0.0
                    line.with_context(skip_seq_discount=True).write({"discount": eff})
                elif "seq_discount_input" in vals and not vals.get("seq_discount_input"):
                    line.with_context(skip_seq_discount=True).write({"discount": 0.0})

        return res
