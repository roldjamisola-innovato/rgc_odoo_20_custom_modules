from odoo import models, fields, api

class SoaReportWizard(models.TransientModel):
    _name = 'soa.report.wizard'
    _description = 'Statement of Account Wizard'

    partner_id = fields.Many2one('res.partner', string='Customer / Vendor', required=True)
    
    report_id = fields.Many2one(
        'ir.actions.report', 
        string='Report Template', 
        required=True,
        domain="[('model', '=', 'res.partner'), ('report_type', 'in', ['qweb-pdf', 'qweb-html']), ('name', 'not ilike', 'raw')]"
    )
    date_from = fields.Date(string='From Date', required=True)
    date_to = fields.Date(string='To Date', required=True)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get('active_id'):
            res['partner_id'] = self.env.context.get('active_id')
            
        default_report = self.env['ir.actions.report'].sudo().search([
            ('model', '=', 'res.partner'),
            ('name', 'not ilike', 'raw')
        ], limit=1)
        
        if default_report:
            res['report_id'] = default_report.id
            
        return res

    def action_print_report(self):
        self.ensure_one()
        return self.report_id.sudo().with_context(
            soa_date_from=self.date_from,
            soa_date_to=self.date_to,
        ).report_action(self.partner_id.sudo())