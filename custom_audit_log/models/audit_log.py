import json
import logging

from odoo import api, fields, models


_logger = logging.getLogger(__name__)


class CustomAuditLog(models.Model):
    _name = 'custom.audit.log'
    _description = 'Audit Log'
    _order = 'event_datetime desc, id desc'

    event_datetime = fields.Datetime(default=fields.Datetime.now, required=True, index=True)
    user_id = fields.Many2one('res.users', required=True, index=True, ondelete='restrict')
    department_id = fields.Many2one(
        'hr.department',
        string='Department',
        compute='_compute_department_id',
        compute_sudo=True,
        store=True,
        index=True,
        readonly=True,
    )
    company_id = fields.Many2one('res.company', index=True, ondelete='set null')

    model = fields.Char(required=True, index=True)
    res_id = fields.Integer(index=True)
    operation = fields.Selection(
        [
            ('create', 'Create'),
            ('write', 'Write'),
            ('unlink', 'Delete'),
            ('login', 'Login'),
            ('message', 'Message'),
            ('activity', 'Activity'),
        ],
        required=True,
        index=True,
    )

    route = fields.Char(index=True)
    rpc_model = fields.Char(index=True)
    rpc_method = fields.Char(index=True)

    record_name = fields.Char(index=True)
    old_vals = fields.Json()
    new_vals = fields.Json()
    vals = fields.Json()  # backward-compatible payload field
    request = fields.Json()

    summary = fields.Char(compute='_compute_description')
    description = fields.Text(compute='_compute_description')

    @api.depends(
        'user_id',
        'company_id',
        'model',
        'res_id',
    )
    def _compute_department_id(self):
        for rec in self:
            dept_id = rec._get_user_department(rec.user_id, rec.company_id)
            if not dept_id:
                dept_id = rec._get_record_department(rec.model, rec.res_id)
            rec.department_id = dept_id

    def _get_user_department(self, user, log_company=False):
        if not user:
            return False

        user = user.sudo().with_context(active_test=False)

        if log_company:
            log_company = log_company.sudo()

            # Prefer employee mapping in the same company as the log entry.
            company_emp = user.with_company(log_company).employee_id.sudo()
            if company_emp and company_emp.department_id:
                return company_emp.department_id.id

        # First try the employee resolved by current company context.
        user_employee = user.employee_id.sudo()
        if user_employee and user_employee.department_id:
            return user_employee.department_id.id

        # Fallback to any linked employee with a department. Prefer log company.
        employees = user.employee_ids.sudo()
        if not employees:
            return False

        if log_company:
            same_company_emp = employees.filtered(
                lambda emp: emp.company_id == log_company and emp.department_id
            )[:1]
            if same_company_emp:
                return same_company_emp.department_id.id

        any_emp = employees.filtered(lambda emp: emp.department_id)[:1]
        return any_emp.department_id.id if any_emp else False

    def _get_record_department(self, model_name, res_id):
        if not model_name or not res_id:
            return False

        try:
            record = self.env[model_name].sudo().browse(res_id).exists()
        except Exception:
            return False

        if not record:
            return False

        # Direct department on the audited record.
        field = record._fields.get('department_id')
        if field and field.type == 'many2one' and field.comodel_name == 'hr.department':
            if record.department_id:
                return record.department_id.id

        # Department through employee relation.
        field = record._fields.get('employee_id')
        if field and field.type == 'many2one' and field.comodel_name in ('hr.employee', 'hr.employee.public'):
            if record.employee_id and record.employee_id.department_id:
                return record.employee_id.department_id.id

        # Department through user relation.
        field = record._fields.get('user_id')
        if field and field.type == 'many2one' and field.comodel_name == 'res.users':
            if record.user_id:
                company = record.company_id if 'company_id' in record._fields else False
                return self._get_user_department(record.user_id, company)

        return False

    @api.model
    def backfill_missing_departments(self, batch_size=1000, commit_every_batch=True):
        """Fill blank stored department_id values for historical logs in batches.

        Example (odoo shell):
            env['custom.audit.log'].backfill_missing_departments(batch_size=1000)
        """
        batch_size = max(int(batch_size or 1000), 1)
        processed = 0
        updated = 0
        last_id = 0

        while True:
            logs = self.search([
                ('id', '>', last_id),
                ('department_id', '=', False),
            ], order='id asc', limit=batch_size)
            if not logs:
                break

            for rec in logs:
                dept_id = rec._get_user_department(rec.user_id, rec.company_id)
                if not dept_id:
                    dept_id = rec._get_record_department(rec.model, rec.res_id)

                if dept_id:
                    rec.department_id = dept_id
                    updated += 1

                processed += 1

            last_id = logs[-1].id

            if commit_every_batch:
                self.env.cr.commit()

            _logger.info(
                'custom.audit.log backfill progress: processed=%s updated=%s last_id=%s',
                processed,
                updated,
                last_id,
            )

        return {
            'processed': processed,
            'updated': updated,
            'remaining_blank': self.search_count([('department_id', '=', False)]),
        }

    @api.depends('operation', 'model', 'res_id', 'record_name', 'old_vals', 'new_vals', 'vals', 'request')
    def _compute_description(self):
        def _truncate(text, limit=180):
            if not text:
                return ''
            text = str(text)
            return text if len(text) <= limit else (text[:limit] + '…')

        def _display(value):
            return value if value not in ('', None) else '(empty)'

        def _value_to_label(field_info, value):
            ftype = (field_info or {}).get('type')
            if value in (None, False):
                return ''

            if ftype == 'boolean':
                return 'Yes' if bool(value) else 'No'

            if ftype == 'selection':
                try:
                    sel = dict((field_info or {}).get('selection') or [])
                    return sel.get(value, value)
                except Exception:
                    return value

            # read() often returns many2one as [id, display_name]
            if ftype == 'many2one':
                if isinstance(value, (list, tuple)) and len(value) >= 2:
                    return value[1]
                return str(value)

            # read() often returns x2many as list of ids
            if ftype in ('many2many', 'one2many'):
                if isinstance(value, (list, tuple)):
                    if not value:
                        return ''
                    # Keep it readable: show a count, not raw IDs
                    return f"{len(value)} item(s)"
                return str(value)

            if isinstance(value, (dict, list)):
                try:
                    return _truncate(json.dumps(value, ensure_ascii=False))
                except Exception:
                    return _truncate(str(value))

            return _truncate(value)

        # Technical/noisy fields to hide from end users
        hidden_fields = {
            'id',
            '__last_update',
            'create_uid',
            'create_date',
            'write_uid',
            'write_date',
            'display_name',
        }

        # Group by model to avoid repeated fields_get calls
        recs_by_model = {}
        for rec in self:
            recs_by_model.setdefault(rec.model, self.browse())
            recs_by_model[rec.model] |= rec

        for model_name, recs in recs_by_model.items():
            Model = None
            model_label = model_name
            try:
                Model = self.env[model_name]
                model_label = getattr(Model, '_description', model_name) or model_name
            except Exception:
                Model = None

            # collect needed field names
            all_field_names = set()
            for rec in recs:
                all_field_names |= set((rec.old_vals or {}).keys())
                all_field_names |= set((rec.new_vals or {}).keys())
                all_field_names |= set((rec.vals or {}).keys())
            all_field_names -= hidden_fields

            fields_info = {}
            if Model and all_field_names:
                try:
                    fields_info = Model.fields_get(list(all_field_names), attributes=['string', 'type', 'selection', 'relation'])
                except Exception:
                    fields_info = {}

            for rec in recs:
                # Default values
                rec.summary = ''
                rec.description = ''

                # Login: concise message
                if rec.operation == 'login':
                    rec.summary = 'Login'
                    path = (rec.request or {}).get('path') if isinstance(rec.request, dict) else None
                    rec.description = f"Login{(' on ' + path) if path else ''}".strip()
                    continue

                # Chatter message: use stored vals
                if rec.operation == 'message':
                    payload = rec.vals or {}
                    title = payload.get('title') or 'Message'
                    rec.summary = title
                    lines = []
                    if rec.record_name:
                        lines.append(f"• {rec.record_name}")
                    if payload.get('changes'):
                        for ch in payload.get('changes'):
                            lines.append(f"• {ch}")
                    elif payload.get('body'):
                        lines.append(payload.get('body'))
                    rec.description = (rec.summary + "\n" + "\n".join(lines)).strip() if lines else rec.summary
                    continue

                # Scheduled activity: use stored vals
                if rec.operation == 'activity':
                    payload = rec.vals or {}
                    title = payload.get('title') or 'Activity'
                    rec.summary = title
                    lines = []
                    if payload.get('type'):
                        lines.append(f"• {payload.get('type')}")
                    if payload.get('deadline'):
                        lines.append(f"• Due: {payload.get('deadline')}")
                    if payload.get('note'):
                        lines.append(payload.get('note'))
                    rec.description = (rec.summary + "\n" + "\n".join(lines)).strip() if lines else rec.summary
                    continue

                # Delete
                if rec.operation == 'unlink':
                    rec.summary = f"{model_label} deleted"
                    rec.description = 'Deleted'
                    continue

                old_vals = rec.old_vals or {}
                new_vals = rec.new_vals or rec.vals or {}

                # Friendly headline like chatter
                record_part = f" ({rec.record_name})" if rec.record_name else ''

                # Special: Sales Order state mapping (common expectation)
                if rec.model == 'sale.order' and rec.operation == 'write' and 'state' in new_vals:
                    new_state = new_vals.get('state')
                    if new_state == 'sale':
                        rec.summary = 'Quotation confirmed'
                    elif new_state == 'cancel':
                        rec.summary = 'Quotation cancelled'
                    else:
                        rec.summary = f"Sales Order updated{record_part}"
                elif rec.operation == 'create':
                    rec.summary = f"{model_label} created{record_part}"
                else:
                    rec.summary = f"{model_label} updated{record_part}"

                # Build bullet list of changes
                lines = []
                keys = set()
                if rec.operation == 'create':
                    keys = set(new_vals.keys())
                else:
                    keys = set(old_vals.keys()) | set(new_vals.keys())

                keys -= hidden_fields

                for key in sorted(keys):
                    # Hide technical/noisy fields
                    if key in hidden_fields:
                        continue
                    field_info = fields_info.get(key) or {}
                    label = field_info.get('string') or key

                    old_v = old_vals.get(key)
                    new_v = new_vals.get(key)

                    # Skip unchanged values for write
                    if rec.operation != 'create' and old_v == new_v:
                        continue

                    old_label = _value_to_label(field_info, old_v)
                    new_label = _value_to_label(field_info, new_v)

                    if rec.operation == 'create':
                        # Only show populated fields to keep it clean
                        if new_label in ('', None):
                            continue
                        lines.append(f"- {label}: {_display(new_label)}")
                    else:
                        lines.append(f"- {label}: {_display(old_label)} -> {_display(new_label)}")

                # If we ended up with nothing, keep a small, readable message
                if not lines:
                    rec.description = rec.summary
                else:
                    if rec.operation == 'write':
                        rec.description = rec.summary + f"\nChanges ({len(lines)}):\n" + "\n".join(lines)
                    elif rec.operation == 'create':
                        rec.description = rec.summary + f"\nInitial values ({len(lines)}):\n" + "\n".join(lines)
                    else:
                        rec.description = rec.summary + "\n" + "\n".join(lines)

    @api.model_create_multi
    def create(self, vals_list):
        # Keep regular create behavior; audit entries are created via sudo from hooks.
        return super().create(vals_list)
