# -*- coding: utf-8 -*-
from odoo import models, fields, api

class PaymentAdjustmentLine(models.TransientModel):
    _name = 'payment.adjustment.line'
    _description = 'Payment Adjustment Line'

    name = fields.Char(string='Label / Description', required=True)

    withholding_register_id = fields.Many2one(
        'account.payment.register',
        string='Withholding Register',
        ondelete='cascade'
    )
    
    deduction_register_id = fields.Many2one(
        'account.payment.register',
        string='Deduction Register',
        ondelete='cascade'
    )

    account_id = fields.Many2one(
        'account.account',
        string='Account',
        required=True,
        domain="[('company_ids', 'in', company_id), ('active', '=', True)]"
    )
    
    amount = fields.Monetary(
        string='Amount',
        required=True,
        currency_field='currency_id'
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        compute='_compute_currency_and_company',
        readonly=True
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        compute='_compute_currency_and_company',
        readonly=True
    )

    @api.depends('withholding_register_id', 'deduction_register_id')
    def _compute_currency_and_company(self):
        for record in self:
            parent = record.withholding_register_id or record.deduction_register_id
            record.currency_id = parent.currency_id if parent else False
            record.company_id = parent.company_id if parent else False