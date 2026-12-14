# -*- coding: utf-8 -*-
from odoo import fields, models


class StockMove(models.Model):
    _inherit = 'stock.move'

    intercompany_unit_cost = fields.Float(
        string='Intercompany Unit Cost',
        digits='Product Price',
        copy=True,
        help="Unit cost captured from the sending company's AVCO at the time "
             "the intercompany transfer was triggered. Used on the receiving "
             "company's mirror picking so both sides share the same cost.",
    )
    intercompany_cost_set = fields.Boolean(
        string='Intercompany Cost Captured',
        copy=True,
        help="True when the sender's cost was captured on this move. Allows a "
             "captured cost of 0 (FOC items) to be applied strictly instead of "
             "falling back to the receiving company's own cost.",
    )

    def _get_dest_account(self, accounts_data):
        """Route outgoing intercompany transfers to the Transfer-Out account
        (e.g. 110109) instead of the standard stock output account."""
        if (self.picking_id.is_intercompany_sender
                and self.company_id.intercompany_out_account_id):
            return self.company_id.intercompany_out_account_id.id
        return super()._get_dest_account(accounts_data)

    def _get_src_account(self, accounts_data):
        """Route incoming intercompany transfers to the Transfer-In account
        (e.g. 200203) instead of the standard stock input account."""
        if (self.picking_id.auto_generated
                and self.company_id.intercompany_in_account_id):
            return self.company_id.intercompany_in_account_id.id
        return super()._get_src_account(accounts_data)

    def _get_price_unit(self):
        """Use the sender's captured AVCO cost for auto-generated (receiver)
        pickings so the receiving company values stock at the same cost.

        Odoo 18 returns a dict from _get_price_unit(); we preserve that
        structure and only substitute the cost values. A captured cost of 0
        is applied as-is (strict AVCO transfer). Moves created before the
        intercompany_cost_set flag existed still use their non-zero cost."""
        result = super()._get_price_unit()
        if self.picking_id.auto_generated and (
                self.intercompany_cost_set or self.intercompany_unit_cost):
            if isinstance(result, dict):
                return {k: self.intercompany_unit_cost for k in result}
            return self.intercompany_unit_cost
        return result
