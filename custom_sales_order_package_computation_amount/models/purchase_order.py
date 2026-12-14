# -*- coding: utf-8 -*-

from odoo import api, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def _get_vat_registered_fp(self):
        """Return the 'VAT Registered' fiscal position for the current company, or False."""
        return self.env["account.fiscal.position"].search([
            ("name", "=", "VAT Registered"),
            ("company_id", "=", (self.company_id or self.env.company).id),
        ], limit=1)

    @api.onchange("partner_id", "company_id")
    def onchange_partner_id(self):
        """Replace vendor's EWT fiscal position on PO with 'VAT Registered' by default."""
        result = super().onchange_partner_id()
        if self.partner_id:
            vat_fp = self._get_vat_registered_fp()
            if vat_fp:
                self.fiscal_position_id = vat_fp
        return result

    @api.model_create_multi
    def create(self, vals_list):
        """Ensure 'VAT Registered' fiscal position on programmatically created POs."""
        records = super().create(vals_list)
        for po in records:
            if po.partner_id:
                vat_fp = po._get_vat_registered_fp()
                if vat_fp and po.fiscal_position_id != vat_fp:
                    po.fiscal_position_id = vat_fp
        return records

    def _prepare_invoice(self):
        """Restore vendor's actual fiscal position (with EWT) when creating a vendor bill."""
        invoice_vals = super()._prepare_invoice()
        partner = self.partner_id.commercial_partner_id
        if partner and partner.property_account_position_id:
            invoice_vals["fiscal_position_id"] = partner.property_account_position_id.id
        return invoice_vals

    @api.onchange("requisition_id")
    def _onchange_requisition_id(self):
        result = super(
            PurchaseOrder,
            self.with_context(from_purchase_requisition=True),
        )._onchange_requisition_id()

        if not self.requisition_id:
            return result

        req_lines = [rl for rl in self.requisition_id.line_ids if rl.product_id]
        po_lines = [l for l in self.order_line if l.product_id]

        for req_line, po_line in zip(req_lines, po_lines):
            po_line.price_unit = req_line.price_unit
            if req_line.uom_id:
                po_line.uom_id = req_line.uom_id
            if req_line.product_qty:
                po_line.product_qty = req_line.product_qty

        return result
