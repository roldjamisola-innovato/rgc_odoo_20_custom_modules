from odoo import models
from odoo.fields import Domain


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _search(self, domain, *args, **kwargs):
        """Bound SOA report searches to the wizard's date range."""
        date_from = self.env.context.get('soa_date_from')
        date_to = self.env.context.get('soa_date_to')

        if date_from or date_to:
            extra_domain = ['|', ('invoice_date', '=', False)]
            if date_from and date_to:
                extra_domain += ['&', ('invoice_date', '>=', date_from), ('invoice_date', '<=', date_to)]
            elif date_from:
                extra_domain.append(('invoice_date', '>=', date_from))
            else:
                extra_domain.append(('invoice_date', '<=', date_to))
            domain = Domain.AND([domain, extra_domain])

        return super()._search(domain, *args, **kwargs)
