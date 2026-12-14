import logging
import json

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

try:
    from odoo.http import request as http_request
except Exception:  # pragma: no cover
    http_request = None


class BaseAudit(models.AbstractModel):
    _inherit = 'base'

    # Skip technical/noisy models to keep audit trail useful and to avoid
    # interfering with upgrades/registry operations.
    _custom_audit_log_model_blacklist = {
        'custom.audit.log',
        'ir.module.module',
        'ir.module.module.dependency',
        'ir.model',
        'ir.model.fields',
        'ir.ui.view',
        'ir.ui.menu',
        'ir.actions.act_window',
        'ir.cron',
        'ir.config_parameter',
        'ir.attachment',
        'bus.bus',
        'bus.presence',
        # We capture these via dedicated hooks to keep descriptions readable.
        'mail.message',
        'mail.notification',
        'mail.tracking.value',
        'mail.activity',
    }

    def _audit_log_disabled(self):
        return bool(
            self.env.context.get('custom_audit_log_disabled')
            or self.env.context.get('install_mode')
        )

    def _audit_log_skip_model(self):
        return self._name in self._custom_audit_log_model_blacklist or self._name.startswith('ir.')

    def _audit_log_get_request_metadata(self):
        if not http_request or not getattr(http_request, 'httprequest', None):
            return {}

        req = http_request.httprequest
        # Be careful with privacy: store only basic request info.
        return {
            'method': getattr(req, 'method', None),
            'path': getattr(req, 'path', None),
            'remote_addr': getattr(req, 'remote_addr', None),
            'user_agent': req.headers.get('User-Agent') if getattr(req, 'headers', None) else None,
        }

    def _audit_log_json_safe(self, value):
        try:
            json.dumps(value)
            return value
        except Exception:
            try:
                return json.loads(json.dumps(value, default=str))
            except Exception:
                return {}

    def _audit_log_scrub_secrets(self, value):
        secret_keys = {'password', 'passwd', 'new_password', 'confirm_password'}

        if isinstance(value, dict):
            scrubbed = {}
            for key, val in value.items():
                key_str = str(key)
                if key_str.lower() in secret_keys or 'password' in key_str.lower() or 'passwd' in key_str.lower():
                    scrubbed[key] = '***'
                else:
                    scrubbed[key] = self._audit_log_scrub_secrets(val)
            return scrubbed
        if isinstance(value, (list, tuple)):
            return [self._audit_log_scrub_secrets(v) for v in value]
        return value

    def _audit_log_get_route_rpc_metadata(self):
        if not http_request:
            return {}

        route = None
        rpc_model = None
        rpc_method = None

        try:
            if getattr(http_request, 'httprequest', None):
                route = getattr(http_request.httprequest, 'path', None)
            payload = getattr(http_request, 'jsonrequest', None)
            if isinstance(payload, dict):
                params = payload.get('params') or {}
                # Common for /web/dataset/call_kw
                rpc_model = params.get('model')
                rpc_method = params.get('method')
        except Exception:
            return {}

        return {
            'route': route,
            'rpc_model': rpc_model,
            'rpc_method': rpc_method,
        }

    def _audit_log_create_entry(self, *, operation, res_id=None, record_name=None, old_vals=None, new_vals=None, vals=None):
        if self._audit_log_disabled() or self._audit_log_skip_model():
            return

        try:
            route_rpc = self._audit_log_get_route_rpc_metadata()
            safe_old = self._audit_log_json_safe(self._audit_log_scrub_secrets(old_vals or {}))
            safe_new = self._audit_log_json_safe(self._audit_log_scrub_secrets(new_vals or {}))
            safe_vals = self._audit_log_json_safe(self._audit_log_scrub_secrets(vals or {}))
            safe_request = self._audit_log_json_safe(self._audit_log_scrub_secrets(self._audit_log_get_request_metadata()))
            actor_user = self.env.user.sudo()
            actor_company_id = actor_user.company_id.id if actor_user and actor_user.company_id else False
            self.env['custom.audit.log'].sudo().with_context(custom_audit_log_disabled=True).create([
                {
                    'event_datetime': fields.Datetime.now(),
                    'user_id': self.env.user.id,
                    'company_id': actor_company_id,
                    'model': self._name,
                    'res_id': res_id or False,
                    'operation': operation,
                    'route': route_rpc.get('route'),
                    'rpc_model': route_rpc.get('rpc_model'),
                    'rpc_method': route_rpc.get('rpc_method'),
                    'record_name': record_name,
                    'old_vals': safe_old,
                    'new_vals': safe_new,
                    'vals': safe_vals,
                    'request': safe_request,
                }
            ])
        except Exception:
            # Never block business operations because of audit logging.
            _logger.exception('Failed to create audit log entry for %s %s', self._name, operation)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if self._audit_log_disabled() or self._name == 'custom.audit.log':
            return records

        for record, vals in zip(records, vals_list):
            changed_fields = list((vals or {}).keys())
            new_vals = {}
            if changed_fields:
                try:
                    new_vals = record.read(changed_fields)[0]
                except Exception:
                    new_vals = vals
            self._audit_log_create_entry(
                operation='create',
                res_id=record.id,
                record_name=getattr(record, 'display_name', None),
                old_vals={},
                new_vals=new_vals,
                vals=vals,
            )
        return records

    def write(self, vals):
        if self._audit_log_disabled() or self._name == 'custom.audit.log':
            return super().write(vals)

        changed_fields = list((vals or {}).keys())
        before = {}
        if changed_fields:
            try:
                for record in self:
                    before[record.id] = record.read(changed_fields)[0]
            except Exception:
                before = {}

        res = super().write(vals)
        if self._audit_log_disabled() or self._name == 'custom.audit.log':
            return res

        # Log one entry per record so filtering by res_id is easy.
        for record in self:
            after_vals = {}
            if changed_fields:
                try:
                    after_vals = record.read(changed_fields)[0]
                except Exception:
                    after_vals = vals
            self._audit_log_create_entry(
                operation='write',
                res_id=record.id,
                record_name=getattr(record, 'display_name', None),
                old_vals=before.get(record.id, {}),
                new_vals=after_vals,
                vals=vals,
            )
        return res

    def unlink(self):
        if self._audit_log_disabled() or self._name == 'custom.audit.log':
            return super().unlink()

        snapshot = [(rec.id, getattr(rec, 'display_name', None)) for rec in self]
        model_name = self._name
        res = super().unlink()

        # Use self.env after unlink; records are gone.
        for res_id, record_name in snapshot:
            self.env[model_name]._audit_log_create_entry(
                operation='unlink',
                res_id=res_id,
                record_name=record_name,
                old_vals={},
                new_vals={},
                vals={},
            )
        return res
