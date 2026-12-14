from odoo import models, api

class AccountMoveExtended(models.Model):
    _inherit = 'account.move'
    
    @api.model
    def get_classification_for_partner(self, partner_id, date_from, date_to):
        invoices = self.search([
            ('partner_id', '=', partner_id),
            ('state', '=', 'posted'),
            ('move_type', 'in', ('out_invoice', 'out_refund', 'in_invoice', 'in_refund')),
            ('date', '>=', date_from),
            ('date', '<=', date_to),
        ])
        
        if not invoices:
            return ''
        
        classifications = set(invoices.mapped('x_item_classification'))
        classifications.discard(False)
        classifications.discard(None)
        classifications.discard('')
        
        has_goods = 'goods' in classifications
        has_services = 'services' in classifications
        has_both = 'both' in classifications
        
        if has_both or (has_goods and has_services):
            return 'Goods & Services'
        elif has_goods:
            return 'Goods'
        elif has_services:
            return 'Services'
        
        return ''


class PhilippineSLSPReportHandlerInherit(models.AbstractModel):

    _inherit = 'l10n_ph.slsp.report.handler'

    def _custom_line_postprocessor(self, report, options, lines):
        lines = super()._custom_line_postprocessor(report, options, lines)
        option_columns = (options or {}).get('columns') or []
        
        class_col_idx = None
        for i, c in enumerate(option_columns):
            if c.get('expression_label') == 'classification_label':
                class_col_idx = i
                break

        if class_col_idx is None:
            return lines

        date_from = options.get('date', {}).get('date_from', '')
        date_to = options.get('date', {}).get('date_to', '')
        
        for line in lines:
            cols = line.get('columns')
            if not isinstance(cols, list):
                continue
                
            try:
                model, model_id = report._get_model_info_from_id(line.get('id'))
            except Exception:
                continue
                
            if model == 'res.partner' and isinstance(model_id, int):
                classification = self.env['account.move'].get_classification_for_partner(
                    model_id, date_from, date_to
                )
                
                if len(cols) <= class_col_idx:
                    cols.extend({} for _ in range(class_col_idx + 1 - len(cols)))
                    
                cols[class_col_idx] = {
                    **(cols[class_col_idx] or {}),
                    'name': classification,
                    'no_format': classification,
                    'figure_type': 'string',
                    'is_zero': not bool(classification),
                }

        return lines