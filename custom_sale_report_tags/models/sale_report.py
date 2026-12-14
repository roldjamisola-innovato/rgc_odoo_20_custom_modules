from odoo import fields, models


class SaleReport(models.Model):
    _inherit = "sale.report"

    x_salesperson_char = fields.Char(string="Sales Person", readonly=True)
    # Backward-compatible alias in case old XML still references this field.
    x_studio_tag_ids = fields.Char(string="Sales Person", readonly=True)

    def _select_sale(self):
        return (
            super()._select_sale()
            + ", s.x_salesperson_char AS x_salesperson_char"
            + ", s.x_salesperson_char AS x_studio_tag_ids"
        )

    def _group_by_sale(self):
        return super()._group_by_sale() + ", s.x_salesperson_char"
