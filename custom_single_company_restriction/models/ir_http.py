from odoo import api, models


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    @api.model
    def session_info(self):
        result = super().session_info()
        user = self.env.user
        # Expose the restriction flag to the frontend via session info.
        # Admins are never restricted regardless of the field value.
        result['single_company_restriction'] = (
            bool(user.single_company_restriction) and not user._is_admin()
        )
        return result
