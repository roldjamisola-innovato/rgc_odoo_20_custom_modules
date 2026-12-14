from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Add the Business Style field to the partner model
    x_business_style = fields.Char(string="Business Style")
