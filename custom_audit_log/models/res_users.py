import logging

from odoo import fields, models

_logger = logging.getLogger(__name__)


class ResUsers(models.Model):
    _inherit = 'res.users'

    audit_log_ids = fields.One2many(
        'custom.audit.log',
        'user_id',
        string='Audit Logs',
    )

    def _check_credentials(self, password, *args, **kwargs):
        # Log successful logins only. Never log passwords.
        res = super()._check_credentials(password, *args, **kwargs)
        if self.env.context.get('install_mode'):
            return res
        try:
            request_meta = {}
            try:
                from odoo.http import request as http_request

                if http_request and getattr(http_request, 'httprequest', None):
                    req = http_request.httprequest
                    request_meta = {
                        'method': getattr(req, 'method', None),
                        'path': getattr(req, 'path', None),
                        'remote_addr': getattr(req, 'remote_addr', None),
                        'user_agent': req.headers.get('User-Agent') if getattr(req, 'headers', None) else None,
                    }
            except Exception:
                request_meta = {}

            for user in self:
                actor_user = user.sudo()
                user.env['custom.audit.log'].sudo().with_context(custom_audit_log_disabled=True).create([
                    {
                        'user_id': user.id,
                        'company_id': actor_user.company_id.id if actor_user.company_id else False,
                        'model': 'res.users',
                        'res_id': user.id,
                        'operation': 'login',
                        'record_name': user.display_name,
                        'vals': {},
                        'request': request_meta,
                    }
                ])
        except Exception:
            _logger.exception('Failed to log login event')
        return res
