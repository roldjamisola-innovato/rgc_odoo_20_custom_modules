import csv
import io
import json

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import request


class AuditLogController(http.Controller):
    def _check_access(self):
        user = request.env.user
        if user.has_group('custom_audit_log.group_audit_log_reader') or user.has_group('base.group_system'):
            return
        raise AccessError('You are not allowed to access audit logs.')

    @http.route('/custom_audit_log/logs', type='jsonrpc', auth='user', methods=['POST'], csrf=False)
    def get_audit_logs(self, domain=None, fields=None, limit=200, offset=0, order='event_datetime desc, id desc'):
        """Return audit logs as JSON.

        Params (all optional):
          - domain: Odoo domain list
          - fields: list of fields to read
          - limit/offset/order
        """
        self._check_access()

        domain = domain or []
        fields = fields or [
            'id',
            'event_datetime',
            'user_id',
            'company_id',
            'model',
            'res_id',
            'operation',
            'record_name',
            'description',
            'old_vals',
            'new_vals',
            'vals',
            'request',
        ]

        AuditLog = request.env['custom.audit.log'].sudo()
        total = AuditLog.search_count(domain)
        logs = AuditLog.search(domain, limit=int(limit), offset=int(offset), order=order)
        return {
            'count': total,
            'results': logs.read(fields),
        }

    @http.route('/custom_audit_log/logs.csv', type='http', auth='user', methods=['GET'], csrf=False)
    def export_audit_logs_csv(self, domain=None, limit=None, offset=0, order='event_datetime desc, id desc'):
        """Download audit logs as CSV.

        Query params:
          - domain: JSON-encoded Odoo domain list
          - limit/offset/order
        """
        self._check_access()

        parsed_domain = []
        if domain:
            try:
                parsed_domain = json.loads(domain)
                if not isinstance(parsed_domain, list):
                    parsed_domain = []
            except Exception:
                parsed_domain = []

        AuditLog = request.env['custom.audit.log'].sudo()
        logs = AuditLog.search(
            parsed_domain,
            limit=int(limit) if limit else None,
            offset=int(offset or 0),
            order=order,
        )

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            'id',
            'event_datetime',
            'user',
            'company',
            'operation',
            'model',
            'res_id',
            'record_name',
            'description',
            'route',
            'rpc_model',
            'rpc_method',
            'old_vals',
            'new_vals',
            'vals',
            'request',
        ])

        for log in logs:
            writer.writerow([
                log.id,
                log.event_datetime,
                log.user_id.display_name if log.user_id else '',
                log.company_id.display_name if log.company_id else '',
                log.operation or '',
                log.model or '',
                log.res_id or '',
                log.record_name or '',
                (log.description or '').replace('\r', ''),
                log.route or '',
                log.rpc_model or '',
                log.rpc_method or '',
                json.dumps(log.old_vals or {}, ensure_ascii=False),
                json.dumps(log.new_vals or {}, ensure_ascii=False),
                json.dumps(log.vals or {}, ensure_ascii=False),
                json.dumps(log.request or {}, ensure_ascii=False),
            ])

        content = output.getvalue().encode('utf-8')
        headers = [
            ('Content-Type', 'text/csv; charset=utf-8'),
            ('Content-Disposition', 'attachment; filename="audit_logs.csv"'),
        ]
        return request.make_response(content, headers=headers)
