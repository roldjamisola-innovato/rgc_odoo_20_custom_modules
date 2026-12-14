# -*- coding: utf-8 -*-
import logging
from odoo import models, fields, api
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    has_withholding_tax = fields.Boolean(
        string='Has Withholding Tax',
        default=False,
        help='Enable to add withholding tax adjustments'
    )
    has_commercial_deductions = fields.Boolean(
        string='Has Commercial Deductions',
        default=False,
        help='Enable to add commercial deductions'
    )
    rgc_withholding_line_ids = fields.One2many(
        'payment.adjustment.line',
        'withholding_register_id',
        string='Withholding Tax Lines'
    )
    deduction_line_ids = fields.One2many(
        'payment.adjustment.line',
        'deduction_register_id',
        string='Deduction Lines'
    )
    net_amount = fields.Monetary(
        string='Net Amount',
        compute='_compute_net_amount',
        currency_field='currency_id',
        help='Base payment amount minus all adjustments',
        store=True,
    )

    @api.depends('amount', 'rgc_withholding_line_ids.amount', 'deduction_line_ids.amount', 'has_withholding_tax', 'has_commercial_deductions')
    def _compute_net_amount(self):
        for record in self:
            net = record.amount or 0.0
            if record.has_withholding_tax:
                net -= sum(record.rgc_withholding_line_ids.mapped('amount'))
            if record.has_commercial_deductions:
                net -= sum(record.deduction_line_ids.mapped('amount'))
            record.net_amount = net

    @api.constrains('has_withholding_tax', 'rgc_withholding_line_ids')
    def _check_withholding_lines(self):
        for record in self:
            if record.has_withholding_tax:
                if not record.rgc_withholding_line_ids:
                    raise ValidationError('Withholding Tax is enabled but no withholding lines are defined.')
                if any(line.amount <= 0 for line in record.rgc_withholding_line_ids):
                    raise ValidationError('Withholding Tax amounts must be greater than zero.')

    @api.constrains('has_commercial_deductions', 'deduction_line_ids')
    def _check_deduction_lines(self):
        for record in self:
            if record.has_commercial_deductions:
                if not record.deduction_line_ids:
                    raise ValidationError('Commercial Deductions is enabled but no deduction lines are defined.')
                if any(line.amount <= 0 for line in record.deduction_line_ids):
                    raise ValidationError('Commercial Deductions amounts must be greater than zero.')

    @api.constrains('net_amount')
    def _check_net_amount(self):
        for record in self:
            if record.net_amount < 0:
                raise ValidationError('Net Payment Amount cannot be negative. Total adjustments exceed the gross payment amount.')

    def _get_active_adjustments(self):
        self.ensure_one()
        adjustments = self.env['payment.adjustment.line']
        if self.has_withholding_tax:
            adjustments |= self.rgc_withholding_line_ids
        if self.has_commercial_deductions:
            adjustments |= self.deduction_line_ids
        return adjustments

    # -------------------------------------------------------------------------
    # ODOO 18 HOOK OVERRIDES
    # -------------------------------------------------------------------------

    def _post_payments(self, to_process, edit_mode=False):
        """ Inject adjustment lines directly into draft moves before posting,
            force post draft entries, and preserve gross payment amounts.
        """
        all_adjustments = self._get_active_adjustments()
        if all_adjustments:
            payments = self.env['account.payment'].concat(*[x['payment'] for x in to_process if x.get('payment')])
            if payments:
                _logger.info("[CUSTOM PAYMENTS] Applying EWT/Deduction adjustments to %s payment record(s)...", len(payments))
                self._apply_adjustments_to_draft_moves(payments, all_adjustments)

                ctx = dict(self.env.context, skip_account_move_synchronization=True)

                for item in to_process:
                    if item.get('payment'):
                        item['payment'] = item['payment'].with_context(**ctx)

                res = super(AccountPaymentRegister, self.with_context(**ctx))._post_payments(to_process, edit_mode=edit_mode)

                # FORCE POST draft entries and recompute gross payment amounts
                for payment in payments:
                    move = payment.move_id
                    if move and move.state == 'draft':
                        move.with_context(**ctx).action_post()

                    # Trigger gross payment amounts recomputation
                    payment._recompute_gross_payment_amounts()

                return res

        return super()._post_payments(to_process, edit_mode=edit_mode)

    def _apply_adjustments_to_draft_moves(self, payments, all_adjustments):
        total_wizard_gross = sum(p.amount for p in payments) or 1.0
        is_outbound = self.payment_type == 'outbound'
        num_payments = len(payments)
        allocated_so_far = {adj.id: 0.0 for adj in all_adjustments}

        for index, payment in enumerate(payments):
            move = payment.move_id
            if not move:
                continue

            company = move.company_id
            pay_currency = payment.currency_id or company.currency_id
            comp_currency = company.currency_id

            payment_adj_lines = []
            payment_total_adj = 0.0

            for adj in all_adjustments:
                if index == num_payments - 1:
                    adj_amt = pay_currency.round(adj.amount - allocated_so_far[adj.id])
                else:
                    ratio = payment.amount / total_wizard_gross if total_wizard_gross else (1.0 / num_payments)
                    adj_amt = pay_currency.round(adj.amount * ratio)
                    allocated_so_far[adj.id] += adj_amt

                if adj_amt > 0:
                    payment_total_adj += adj_amt
                    payment_adj_lines.append((adj, adj_amt))

            if not payment_adj_lines:
                continue

            ctx = {
                'skip_account_move_synchronization': True,
                'check_move_validity': False,
            }

            # 1. Update or Unlink Liquidity / Bank / Cash Line
            liquidity_lines = move.line_ids.filtered(
                lambda l: l.account_id.account_type not in ('asset_receivable', 'liability_payable')
            )

            if liquidity_lines:
                liquidity_line = liquidity_lines[0]
                if is_outbound:
                    curr_val = liquidity_line.credit
                    new_val = max(0.0, pay_currency.round(curr_val - payment_total_adj))
                    if pay_currency.is_zero(new_val):
                        # Delete zero-amount liquidity line to keep Journal Entry clean
                        liquidity_line.with_context(**ctx).unlink()
                    else:
                        liquidity_line.with_context(**ctx).write({
                            'credit': new_val,
                            'debit': 0.0,
                            'amount_currency': -new_val,
                        })
                else:
                    curr_val = liquidity_line.debit
                    new_val = max(0.0, pay_currency.round(curr_val - payment_total_adj))
                    if pay_currency.is_zero(new_val):
                        # Delete zero-amount liquidity line to keep Journal Entry clean
                        liquidity_line.with_context(**ctx).unlink()
                    else:
                        liquidity_line.with_context(**ctx).write({
                            'debit': new_val,
                            'credit': 0.0,
                            'amount_currency': new_val,
                        })

            # 2. Directly Create Adjustment Move Lines (EWT, Discount, Bank Fees)
            for adj, adj_amt in payment_adj_lines:
                if pay_currency != comp_currency:
                    adj_amt_comp = pay_currency._convert(
                        adj_amt, comp_currency, company, move.date or fields.Date.context_today(self)
                    )
                else:
                    adj_amt_comp = adj_amt

                if is_outbound:
                    debit_val = 0.0
                    credit_val = adj_amt_comp
                    amt_curr = -adj_amt
                else:
                    debit_val = adj_amt_comp
                    credit_val = 0.0
                    amt_curr = adj_amt

                self.env['account.move.line'].with_context(**ctx).create({
                    'move_id': move.id,
                    'name': adj.name or 'Payment Adjustment',
                    'account_id': adj.account_id.id,
                    'debit': debit_val,
                    'credit': credit_val,
                    'amount_currency': amt_curr,
                    'currency_id': pay_currency.id,
                    'partner_id': move.partner_id.id,
                    'company_id': company.id,
                })