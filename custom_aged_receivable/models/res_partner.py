# -*- coding: utf-8 -*-
from odoo import models, fields


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Ensure category_id field is available (it should be by default)
    # This is the customer tags field
    # No need to add it as it's already in the base partner model
