# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class IntercompanyZeroCostWizard(models.TransientModel):
    """Asks the user to confirm before a delivery sends products to another
    company at 0 cost (strict AVCO transfer)."""
    _name = 'intercompany.zero.cost.wizard'
    _description = 'Intercompany Zero-Cost Transfer Confirmation'

    picking_ids = fields.Many2many('stock.picking', string='Transfers')
    product_ids = fields.Many2many('product.product', string='Products at 0 Cost')
    message = fields.Text(compute='_compute_message')

    @api.depends('picking_ids')
    def _compute_message(self):
        for wizard in self:
            picking = wizard.picking_ids[:1]
            receiver = picking._get_intercompany_target_company() if picking else False
            wizard.message = _(
                "The products below have a cost of 0 in %(sender)s. They will "
                "be transferred to %(receiver)s at 0 cost, which lowers "
                "%(receiver)s's average cost. Continue only if they are "
                "genuine FOC items; otherwise cancel and correct the cost first.",
                sender=picking.company_id.name,
                receiver=receiver.name if receiver else _('the receiving company'),
            )

    def action_confirm(self):
        """Validate the transfers, skipping this zero-cost check."""
        return self.picking_ids.with_context(
            intercompany_zero_cost_confirmed=True).button_validate()
