from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    # 1. Redeclare natin ang discount para hawak ng module mo ang computation
    discount = fields.Float(
        string="Discount (%)",
        compute="_compute_seq_discount",
        store=True,
        readonly=False,
    )
    
    seq_discount_input = fields.Char("Sequential Discount")
    
    effective_discount = fields.Float(
        "Effective Discount",
        compute="_compute_effective_discount",
        store=True,
        readonly=True,
    )
    
    additional_discount = fields.Float(
        string="Additional-Discount (Amount)", 
        default=0.0,
        help="Monetary discount per line deducted from tax base before tax computation."
    )

    @api.model
    def _calc_effective_discount(self, seq_discount_input):
        text = (seq_discount_input or "").strip()
        if not text:
            return 0.0

        parts = [p.strip() for p in text.split('+')]
        if any(not p for p in parts):
            raise ValueError("Invalid sequential discount format")
        if not parts:
            return 0.0

        factor = 1.0
        for part in parts:
            value = float(part)
            if value < 0.0 or value > 100.0:
                raise ValueError("Sequential discount values must be between 0 and 100")
            factor *= (1.0 - (value / 100.0))
        return round((1.0 - factor) * 100.0, 2)

    @api.onchange('additional_discount', 'product_qty', 'price_unit', 'product_id', 'tax_ids', 'uom_id','seq_discount_input','discount')
    def _compute_effective_discount(self):
        for line in self:
            try:
                line.effective_discount = line._calc_effective_discount(line.seq_discount_input)
            except Exception:
                line.effective_discount = 0.0

    # 2. Computes exactly when qty, price, or product changes
    @api.onchange('additional_discount', 'product_qty', 'price_unit', 'product_id', 'tax_ids', 'uom_id','seq_discount_input','discount')
    def _compute_seq_discount(self):
        for line in self:
            seq_value = (line.seq_discount_input or '').strip()
            if seq_value:
                try:
                    line.discount = line._calc_effective_discount(seq_value)
                except Exception:
                    line.discount = 0.0
            else:
                # When there is no sequential discount input, clear any
                # previously stored discount so it does not unexpectedly
                # affect the computed subtotal. Prior code left a
                # retained `discount` value in some flows which caused
                # subtotals to be reduced even when `seq_discount_input`
                # was empty.
                line.discount = 0.0

    # 3. Forces the UI to update immediately while typing
    @api.onchange('additional_discount', 'product_qty', 'price_unit', 'product_id', 'tax_ids', 'uom_id','seq_discount_input','discount')
    def _onchange_seq_discount_input(self):
        warning_needed = False
        for line in self:
            seq_value = (line.seq_discount_input or "").strip()
            if seq_value:
                try:
                    eff_discount = line._calc_effective_discount(seq_value)
                    line.effective_discount = eff_discount
                    line.discount = eff_discount  # Pilitin i-update ang discount UI field
                except Exception:
                    warning_needed = True
            else:
                line.effective_discount = 0.0

        self._compute_amount()

        if warning_needed:
            return {
                'warning': {
                    'title': _('Invalid Sequential Discount'),
                    'message': _('Use format like 10+5+2 and keep every value between 0 and 100.'),
                }
            }

    @api.constrains('seq_discount_input')
    def _check_seq_discount_input(self):
        for line in self:
            value = (line.seq_discount_input or "").strip()
            if not value:
                continue
            try:
                line._calc_effective_discount(value)
            except Exception:
                raise ValidationError(
                    _("Invalid sequential discount '%(value)s'. Use format like 10+5+2 and values between 0 and 100.")
                    % {'value': value}
                )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'seq_discount_input' in vals:
                try:
                    eff = self._calc_effective_discount(vals.get('seq_discount_input'))
                except Exception:
                    eff = 0.0
                vals['discount'] = eff
        return super().create(vals_list)

    def write(self, vals):
        if self.env.context.get('skip_seq_discount'):
            return super().write(vals)

        res = super().write(vals)

        if 'seq_discount_input' in vals or any(line.seq_discount_input for line in self):
            for line in self:
                if line.seq_discount_input:
                    try:
                        eff = line._calc_effective_discount(line.seq_discount_input)
                    except Exception:
                        eff = 0.0
                    line.with_context(skip_seq_discount=True).write({'discount': eff})
                elif 'seq_discount_input' in vals and not vals.get('seq_discount_input'):
                    line.with_context(skip_seq_discount=True).write({'discount': 0.0})

        return res

    @api.onchange('additional_discount', 'product_qty', 'price_unit', 'product_id', 'tax_ids', 'uom_id','seq_discount_input','discount')
    def _onchange_additional_discount(self):
        self._compute_amount()

    def _prepare_account_move_line(self, move=False):
        res = super()._prepare_account_move_line(move)
        if self.seq_discount_input:
            res['seq_discount_input'] = self.seq_discount_input
        if self.additional_discount:
            res['additional_discount'] = self.additional_discount
        return res

    def _prepare_base_line_for_taxes_computation(self):
        base_line = super()._prepare_base_line_for_taxes_computation()

        # Use packaging qty when packaging is selected so that:
        #   subtotal = packaging_qty * price_unit - additional_discount
        if 'product_packaging_id' in self._fields and self.product_packaging_id and 'product_packaging_qty' in self._fields and self.product_packaging_qty:
            qty = float(self.product_packaging_qty)
            base_line['quantity'] = qty
        else:
            qty = self.product_qty or 0.0

        if qty and self.additional_discount:
            discounted_unit_price = self.price_unit * (1 - (self.discount or 0.0) / 100.0)
            base_line.update({
                'price_unit': discounted_unit_price - (self.additional_discount / qty),
                'discount': 0.0,
            })

        return base_line

    @api.depends('product_qty', 'price_unit', 'tax_ids', 'discount', 'additional_discount', 'seq_discount_input', 'product_id', 'uom_id')
    @api.onchange('product_qty', 'price_unit', 'tax_ids', 'discount', 'additional_discount', 'seq_discount_input', 'product_id', 'uom_id')
    def _compute_amount(self):
        for line in self:
            base_line = line._prepare_base_line_for_taxes_computation()
            self.env['account.tax']._add_tax_details_in_base_line(base_line, line.company_id)
            tax_details = base_line.get('tax_details') or {}
            if not isinstance(tax_details, dict):
                tax_details = {}

            subtotal = tax_details.get('total_excluded_currency')
            if subtotal is None:
                subtotal = tax_details.get('raw_total_excluded_currency')
            if subtotal is None:
                subtotal = tax_details.get('total_excluded', 0.0)

            total = tax_details.get('total_included_currency')
            if total is None:
                total = tax_details.get('raw_total_included_currency')
            if total is None:
                total = tax_details.get('total_included', 0.0)

            line.price_subtotal = subtotal
            line.price_total = total
            line.price_tax = line.price_total - line.price_subtotal