from odoo import models, fields

class AccountMove(models.Model):
    _inherit = 'account.move'

    # Related field to easily access the customer's Business Style from the invoice
    x_customer_business_style = fields.Char(
        string="Customer Business Style",
        related='partner_id.x_business_style',
        help="The business style of the customer.",
        readonly=True
    )

    # NEW: Field for manually entering Withholding Tax
    # x_withholding_tax_amount = fields.Monetary(
    #     string="Withholding Tax Amount",
    #     help="Enter the amount of withholding tax to be deducted."
    # )


    # # NEW: Fields for SC/PWD Discount (for report C)
    # x_osca_pwd_id_no = fields.Char(string="OSCA/PWD ID No.")
    # x_sc_pwd_discount = fields.Monetary(string="SC/PWD Discount Amount")

