import logging

from odoo import api, models

_logger = logging.getLogger(__name__)


class MailActivity(models.Model):
    _inherit = 'mail.activity'

    @api.model_create_multi
    def create(self, vals_list):
        activities = super().create(vals_list)

        if self.env.context.get('install_mode') or self.env.context.get('custom_audit_log_disabled'):
            return activities

        for act in activities:
            try:
                if not act.res_model or not act.res_id:
                    continue

                record_name = None
                try:
                    record_name = self.env[act.res_model].browse(act.res_id).display_name
                except Exception:
                    record_name = f"{act.res_model},{act.res_id}"

                payload = {
                    'title': 'Activity scheduled',
                    'type': act.activity_type_id.display_name if act.activity_type_id else None,
                    'deadline': str(act.date_deadline) if act.date_deadline else None,
                    'note': (act.summary or act.note or '')[:400],
                }
                actor_user = (act.create_uid or self.env.user).sudo()

                self.env['custom.audit.log'].sudo().with_context(custom_audit_log_disabled=True).create([
                    {
                        'user_id': actor_user.id,
                        'company_id': actor_user.company_id.id if actor_user.company_id else False,
                        'model': act.res_model,
                        'res_id': act.res_id,
                        'operation': 'activity',
                        'record_name': record_name,
                        'vals': payload,
                        'request': {},
                    }
                ])
            except Exception:
                _logger.exception('Failed to log scheduled activity as user activity')

        return activities

    def write(self, vals):
        if self.env.context.get('install_mode') or self.env.context.get('custom_audit_log_disabled'):
            return super().write(vals)

        res = super().write(vals)

        for act in self:
            try:
                if not act.res_model or not act.res_id:
                    continue

                record_name = None
                try:
                    record_name = self.env[act.res_model].browse(act.res_id).display_name
                except Exception:
                    record_name = f"{act.res_model},{act.res_id}"

                payload = {
                    'title': 'Activity updated',
                    'type': act.activity_type_id.display_name if act.activity_type_id else None,
                    'deadline': str(act.date_deadline) if act.date_deadline else None,
                    'note': (act.summary or act.note or '')[:400],
                }
                actor_user = (act.write_uid or self.env.user).sudo()

                self.env['custom.audit.log'].sudo().with_context(custom_audit_log_disabled=True).create([
                    {
                        'user_id': actor_user.id,
                        'company_id': actor_user.company_id.id if actor_user.company_id else False,
                        'model': act.res_model,
                        'res_id': act.res_id,
                        'operation': 'activity',
                        'record_name': record_name,
                        'vals': payload,
                        'request': {},
                    }
                ])
            except Exception:
                _logger.exception('Failed to log updated activity as user activity')

        return res

    def unlink(self):
        if self.env.context.get('install_mode') or self.env.context.get('custom_audit_log_disabled'):
            return super().unlink()

        snapshot = [(a.create_uid.id if a.create_uid else self.env.user.id, a.res_model, a.res_id) for a in self]
        res = super().unlink()

        for user_id, res_model, res_id in snapshot:
            try:
                if not res_model or not res_id:
                    continue

                record_name = None
                try:
                    record_name = self.env[res_model].browse(res_id).display_name
                except Exception:
                    record_name = f"{res_model},{res_id}"

                payload = {
                    'title': 'Activity removed',
                }
                actor_user = self.env['res.users'].sudo().browse(user_id)

                self.env['custom.audit.log'].sudo().with_context(custom_audit_log_disabled=True).create([
                    {
                        'user_id': user_id,
                        'company_id': actor_user.company_id.id if actor_user and actor_user.company_id else False,
                        'model': res_model,
                        'res_id': res_id,
                        'operation': 'activity',
                        'record_name': record_name,
                        'vals': payload,
                        'request': {},
                    }
                ])
            except Exception:
                _logger.exception('Failed to log removed activity as user activity')

        return res
