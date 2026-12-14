from odoo import models, fields


class AccountMove(models.Model):
    """Extended Account Move model to add classification for SLSP reporting."""
    _inherit = 'account.move'

    x_item_classification = fields.Selection(
        [
            ('goods', 'Goods'),
            ('services', 'Services'),
            ('both', 'Goods & Services')
        ],
        string="Item Classification",
        default='goods',
        help="Classification of items for Philippine Summary List of Sales and Purchases (SLSP) Report"
    )