import logging

from odoo import api, models

_logger = logging.getLogger(__name__)


def _safe_html_to_text(env, html):
    if not html:
        return ''
    try:
        from odoo.tools import html2plaintext

        return (html2plaintext(html) or '').strip()
    except Exception:
        # Fallback: keep it short; avoid storing raw HTML.
        return str(html).replace('\n', ' ').replace('\r', ' ').strip()


class MailMessage(models.Model):
    _inherit = 'mail.message'

    @api.model_create_multi
    def create(self, vals_list):
        messages = super().create(vals_list)

        # Don't create activity entries during module installs/upgrades..
        if self.env.context.get('install_mode') or self.env.context.get('custom_audit_log_disabled'):
            return messages

        for msg in messages:
            try:
                # Target record of the chatter message
                target_model = msg.model
                target_res_id = msg.res_id
                if not target_model or not target_res_id:
                    continue

                record_name = None
                try:
                    record_name = self.env[target_model].browse(target_res_id).display_name
                except Exception:
                    record_name = f"{target_model},{target_res_id}"

                # Build readable changes from tracking values if present
                changes = []
                try:
                    for tv in msg.tracking_value_ids:
                        field_label = getattr(tv, 'field_desc', None) or getattr(tv, 'field', None) or 'Field'
                        old_val = getattr(tv, 'old_value_char', None) or getattr(tv, 'old_value_text', None) or ''
                        new_val = getattr(tv, 'new_value_char', None) or getattr(tv, 'new_value_text', None) or ''
                        # Many2one tracking sometimes uses *_char; keep it readable
                        old_val = str(old_val) if old_val not in (None, False) else ''
                        new_val = str(new_val) if new_val not in (None, False) else ''
                        if old_val == new_val:
                            continue
                        changes.append(f"{field_label}: {old_val} → {new_val}".strip())
                except Exception:
                    changes = []

                subtype = msg.subtype_id.display_name if msg.subtype_id else None
                title = subtype or 'Message'

                body_text = _safe_html_to_text(self.env, msg.body)
                if body_text:
                    body_text = body_text[:400]

                payload = {
                    'title': title,
                    'body': body_text,
                    'changes': changes,
                }
                actor_user = (msg.create_uid or self.env.user).sudo()

                self.env['custom.audit.log'].sudo().with_context(custom_audit_log_disabled=True).create([
                    {
                        'user_id': actor_user.id,
                        'company_id': actor_user.company_id.id if actor_user.company_id else False,
                        'model': target_model,
                        'res_id': target_res_id,
                        'operation': 'message',
                        'record_name': record_name,
                        'vals': payload,
                        'request': {},
                    }
                ])
            except Exception:
                _logger.exception('Failed to log chatter message as user activity')

        return messages
