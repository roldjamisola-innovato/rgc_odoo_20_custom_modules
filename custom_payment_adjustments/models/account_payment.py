# -*- coding: utf-8 -*-
from odoo import models, fields, api


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    def _recompute_gross_payment_amounts(self):
        """ Force updates payment 'amount' and 'amount_company_currency_signed' 
            based on Receivable/Payable move lines (Gross Settled Amount) 
            when Bank Line is 0.00 (e.g. pure EWT or Discount payments).
        """
        for payment in self:
            if payment.move_id:
                rec_pay_lines = payment.move_id.line_ids.filtered(
                    lambda l: l.account_id.account_type in ('asset_receivable', 'liability_payable')
                )
                if rec_pay_lines:
                    pay_curr = payment.currency_id or payment.company_id.currency_id
                    gross_amt = sum(
                        abs(l.amount_currency if l.currency_id == pay_curr and l.amount_currency else l.balance)
                        for l in rec_pay_lines
                    )
                    gross_comp = sum(abs(l.balance) for l in rec_pay_lines)
                    sign = -1 if payment.payment_type == 'outbound' else 1

                    vals = {}
                    if gross_amt > 0:
                        vals['amount'] = gross_amt
                    if gross_comp > 0:
                        vals['amount_company_currency_signed'] = sign * gross_comp

                    if vals:
                        payment.with_context(skip_account_move_synchronization=True).write(vals)

    @api.depends('amount', 'payment_type', 'currency_id', 'company_id', 'date', 'move_id.line_ids.balance')
    def _compute_amount_company_currency_signed(self):
        """ Override native compute to ensure signed amount reflects gross AR/AP settlement. """
        super()._compute_amount_company_currency_signed()
        for payment in self:
            if payment.move_id:
                rec_pay_lines = payment.move_id.line_ids.filtered(
                    lambda l: l.account_id.account_type in ('asset_receivable', 'liability_payable')
                )
                if rec_pay_lines:
                    gross_comp = sum(abs(l.balance) for l in rec_pay_lines)
                    if gross_comp > 0:
                        sign = -1 if payment.payment_type == 'outbound' else 1
                        payment.amount_company_currency_signed = sign * gross_comp