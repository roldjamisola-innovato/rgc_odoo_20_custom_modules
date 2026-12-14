# -*- coding: utf-8 -*-
from odoo import models, fields


class ResCompany(models.Model):
    _inherit = 'res.company'

    shortname = fields.Char(
        string='Short Name',
        help='Short name or code for the company (e.g., AC for Alcoline, BZ for Bottlezone)',
        size=10
    )
