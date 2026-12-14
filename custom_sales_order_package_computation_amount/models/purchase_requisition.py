# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.tools import sql as tools_sql


class PurchaseRequisition(models.Model):
    _inherit = "purchase.requisition"

    agreement_name = fields.Char(string="Agreement Name")

    def _compute_display_name(self):
        col_ok = tools_sql.column_exists(self.env.cr, "purchase_requisition", "agreement_name")
        for rec in self:
            rec.display_name = (rec.agreement_name if col_ok else False) or rec.name

    @api.model
    def _name_search(self, name="", domain=None, operator="ilike", limit=100, order=None):
        domain = list(domain or [])
        if name and tools_sql.column_exists(self.env.cr, "purchase_requisition", "agreement_name"):
            domain = ["|", ("agreement_name", operator, name), ("name", operator, name)] + domain
        return self._search(domain, limit=limit, order=order)
