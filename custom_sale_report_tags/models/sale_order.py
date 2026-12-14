from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    x_salesperson_char = fields.Char(
        string="Salesperson Name",
        compute="_compute_x_salesperson_char",
        store=True,
    )

    @api.depends("x_studio_tags")
    def _compute_x_salesperson_char(self):
        for order in self:
            order.x_salesperson_char = order.x_studio_tags[:1].name or False
