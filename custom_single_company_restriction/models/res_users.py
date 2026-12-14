from odoo import api, fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    single_company_restriction = fields.Boolean(
        string='Single Company Restriction',
        default=False,
        help=(
            "When enabled, this user can only have one company active at a time "
            "in the company switcher. The user may still have multiple companies "
            "configured — they just cannot activate more than one simultaneously. "
            "Administrators are never affected by this restriction."
        ),
    )
