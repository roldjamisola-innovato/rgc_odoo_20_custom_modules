from odoo import models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def get_soa_lines(self, date_from=False, date_to=False, account_type='receivable'):
        domain = [
            ('partner_id', '=', self.id),
            ('parent_state', '=', 'posted')
        ]

        if date_from:
            domain.append(('date', '>=', date_from))
        if date_to:
            domain.append(('date', '<=', date_to))

        if account_type == 'receivable':
            domain.append(('account_id.account_type', '=', 'asset_receivable'))
        elif account_type == 'payable':
            domain.append(('account_id.account_type', '=', 'liability_payable'))

        return self.env['account.move.line'].search(domain, order='date asc')
