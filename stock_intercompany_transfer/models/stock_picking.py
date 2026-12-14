# -*- coding: utf-8 -*-
################################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2024-TODAY Cybrosys Technologies (<https://www.cybrosys.com>)
#    Author: Manasa T P (<https://www.cybrosys.com>)
#
#    This program is free software: you can modify
#    it under the terms of the GNU Affero General Public License (AGPL) as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
#############################################################################
from odoo import Command, models, fields, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero


class StockPickingInherit(models.Model):
    """This class inherits 'stock.picking' and adds required fields """
    _inherit = 'stock.picking'

    auto_generated = fields.Boolean(string='Auto Generated Transfer',
                                    copy=False,
                                    help="Field helps to check the picking is "
                                         "created from an another picking "
                                         "or not")
    is_backorder_button_clicked = fields.Boolean(default=False,
                                                 string='Backorder'
                                                        ' Button Clicked')
    is_intercompany_sender = fields.Boolean(
        string='Intercompany Sender',
        copy=False,
        help="Set to True on the sending company's picking just before "
             "validation so that stock accounting uses the Transfer-Out "
             "account instead of the standard stock output account.",
    )

    def button_validate(self):
        """Creating the internal transfer if it is not created
        from another picking"""
        if not self.env.context.get('intercompany_zero_cost_confirmed'):
            wizard_action = self._action_intercompany_zero_cost_wizard()
            if wizard_action:
                return wizard_action
        active_move = []
        greater_quantity = []
        for move in self.move_ids:
            if move.quantity != 0.0:
                if (move.quantity < move.product_uom_qty or
                        move.quantity > move.product_uom_qty):
                    active_move.append(move.id)
            if move.quantity > move.product_uom_qty:
                greater_quantity.append(move.id)
        if len(greater_quantity) == self.move_ids.search_count([(
                'picking_id', '=', self.id)]):
            if not self.auto_generated:
                self.create_intercompany_transfer()
        if not self.move_ids.search(
                [('picking_id', '=', self.id), ('quantity', '=', 0.0)]):
            if not active_move:
                if not self.auto_generated:
                    self.create_intercompany_transfer()
        return super(StockPickingInherit, self).button_validate()

    def _get_intercompany_target_company(self):
        """Return the company this picking will create an intercompany
        transfer for, or an empty recordset if none applies."""
        self.ensure_one()
        company_id = self.env['res.company'].sudo().search(
            [('partner_id', '=', self.partner_id.id)], limit=1)
        if (company_id and company_id.enable_inter_company_transfer and
                company_id.apply_transfer_type in
                ('all', self.picking_type_id.code)):
            return company_id
        return self.env['res.company']

    def _is_intercompany_zero_cost(self, product):
        """True when the product's cost in this (sending) company is 0 and
        this picking is a delivery, i.e. the receiving company would get the
        stock at 0 cost."""
        self.ensure_one()
        if self.picking_type_id.code != 'outgoing':
            return False
        precision = self.env['decimal.precision'].precision_get(
            'Product Price')
        cost = product.with_company(self.company_id).sudo().standard_price
        return float_is_zero(cost, precision_digits=precision)

    def _action_intercompany_zero_cost_wizard(self):
        """Return the zero-cost confirmation wizard action when a delivery
        would send products at 0 cost to another company, else False."""
        products = self.env['product.product']
        for picking in self:
            if (picking.auto_generated or
                    not picking._get_intercompany_target_company()):
                continue
            products |= picking.move_ids.product_id.filtered(
                picking._is_intercompany_zero_cost)
        if not products:
            return False
        wizard = self.env['intercompany.zero.cost.wizard'].create({
            'picking_ids': [Command.set(self.ids)],
            'product_ids': [Command.set(products.ids)],
        })
        return {
            'name': _('Zero-Cost Intercompany Transfer'),
            'type': 'ir.actions.act_window',
            'res_model': 'intercompany.zero.cost.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
            'context': self.env.context,
        }

    def create_intercompany_transfer(self):
        """Creating the transfer if the selected company is enabled the
        internal transfer option"""
        company_id = self.env['res.company'].sudo().search(
            [('partner_id', '=', self.partner_id.id)], limit=1)
        operation_type_id = False
        location_id = False
        location_dest_id = False

        if company_id and company_id.enable_inter_company_transfer:
            create_transfer = False
            if (self.picking_type_id.code ==
                    company_id.apply_transfer_type or
                    company_id.apply_transfer_type == 'all'):
                create_transfer = True
            if create_transfer:
                # Mark this picking as the intercompany sender so that
                # _get_dest_account routes to the Transfer-Out account (110109)
                # instead of the standard stock output account.
                self.is_intercompany_sender = True
                warehouse_ids = company_id.destination_warehouse_id.sudo()
                if self.picking_type_id.code == 'incoming':
                    operation_type_id = self.env[
                        'stock.picking.type'].sudo().search(
                        [('warehouse_id', 'in', warehouse_ids.ids),
                         ('code', '=', 'outgoing')], limit=1)

                elif self.picking_type_id.code == 'outgoing':
                    operation_type_id = self.env[
                        'stock.picking.type'].sudo().search(
                        [('warehouse_id', 'in', warehouse_ids.ids),
                         ('code', '=', 'incoming')], limit=1)
                else:
                    raise UserError(
                        _('Internal transfer between companies are not allowed'))

                if operation_type_id:
                    if operation_type_id.default_location_src_id:
                        location_id = operation_type_id.default_location_src_id.id
                    elif self.company_id.partner_id:
                        location_id = self.partner_id.property_stock_supplier.id

                    if operation_type_id.default_location_dest_id:
                        location_dest_id = operation_type_id.default_location_dest_id.id
                    elif company_id.partner_id:
                        location_dest_id = company_id.partner_id.property_stock_customer.id
                if location_id and location_dest_id:
                    picking_vals = {
                        'partner_id': self.company_id.partner_id.id,
                        'company_id': company_id.id,
                        'picking_type_id': operation_type_id.id,
                        'location_id': location_id,
                        'location_dest_id': location_dest_id,
                        'auto_generated': True,
                        'origin': self.name
                    }
                    picking_id = self.env['stock.picking'].sudo().create(
                        picking_vals)
                else:
                    raise UserError(
                        _('Please configure appropriate locations '
                          'on Operation type/Partner'))

                zero_cost_products = self.env['product.product']
                for move in self.move_ids:
                    lines = self.move_line_ids.filtered(
                        lambda x: x.product_id == move.product_id)
                    done_qty = sum(lines.mapped('quantity'))
                    if not done_qty:
                        done_qty = sum(lines.move_id.mapped('product_uom_qty'))
                    # Capture the sender's current AVCO unit cost so the
                    # receiving company values the incoming stock at the same
                    # cost rather than its own potentially different AVCO cost.
                    sender_unit_cost = move.product_id.with_company(
                        self.company_id.id
                    ).sudo().standard_price
                    if self._is_intercompany_zero_cost(move.product_id):
                        zero_cost_products |= move.product_id
                    move_vals = {
                        'picking_id': picking_id.id,
                        'picking_type_id': operation_type_id.id,
                        'name': move.name,
                        'product_id': move.product_id.id,
                        'product_uom': move.product_uom.id,
                        'product_uom_qty': done_qty,
                        'location_id': location_id,
                        'location_dest_id': location_dest_id,
                        'company_id': company_id.id,
                        'intercompany_unit_cost': sender_unit_cost,
                        'intercompany_cost_set': True,
                    }
                    self.env['stock.move'].sudo().create(move_vals)
                if picking_id:
                    picking_id.sudo().action_confirm()
                    picking_id.sudo().action_assign()
                    if zero_cost_products:
                        self._post_zero_cost_warning(
                            picking_id, zero_cost_products)

    def _post_zero_cost_warning(self, receiver_picking, products):
        """Post a non-blocking chatter warning on both the sender and receiver
        pickings listing products transferred at 0 cost, so a 0 cost caused
        by human error can be caught before it lowers the receiver's AVCO."""
        product_names = ', '.join(products.mapped('display_name'))
        body = _(
            "Intercompany transfer at ZERO cost: %(products)s. "
            "These products have a cost of 0 in %(sender)s and were "
            "transferred to %(receiver)s at 0 cost. Verify they are genuine "
            "FOC items before selling; a wrong 0 cost will lower "
            "%(receiver)s's average cost.",
            products=product_names,
            sender=self.company_id.name,
            receiver=receiver_picking.sudo().company_id.name,
        )
        if self.env.context.get('intercompany_zero_cost_confirmed'):
            body += ' ' + _('Confirmed by %(user)s.', user=self.env.user.name)
        self.message_post(body=body)
        receiver_picking.sudo().message_post(body=body)
