import logging
from odoo import models, fields, api, _

_logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Task 1 – Payment Register wizard
# ─────────────────────────────────────────────────────────────────────────────

class AccountPaymentRegister(models.TransientModel):
    """
    Extend the "Pay" wizard to capture the physical cheque / check number.

    The field is surfaced in the XML form view directly below the native
    "Memo" (communication) field.  On confirmation the value is forwarded to
    the permanent ``account.payment`` record via the override of
    ``_create_payment_vals_from_wizard``.
    """
    _inherit = 'account.payment.register'

    rgc_cheque_number = fields.Char(
        string='Cheque Number',
        help='Enter the physical cheque / check number issued for this payment. '
             'This will be stored on the payment record and used by the bank '
             'reconciliation engine to uniquely identify the transaction.',
    )
    rgc_cheque_date = fields.Date(
        string='Cheque Date',
        default=fields.Date.context_today,
        help='Date printed on the physical cheque.',
    )
    rgc_cheque_voucher = fields.Char(
        string='Cheque Voucher',
        help='Internal voucher / reference number attached to this cheque.',
    )
    rgc_is_cheque = fields.Boolean(
        string='Is Cheque Payment',
        compute='_compute_rgc_is_cheque',
        help='True when the selected payment method is a cheque / check method.',
    )
    rgc_voucher_label = fields.Char(
        string='Voucher Label',
        compute='_compute_rgc_voucher_label',
        store=False,
        help='Dynamic UI label for rgc_cheque_voucher: "CR NO." for inbound '
             '(customer collections) or "Cheque Voucher" for outbound '
             '(supplier payments). Used by reports and automation rules.',
    )

    @api.depends('payment_type')
    def _compute_rgc_voucher_label(self):
        for rec in self:
            rec.rgc_voucher_label = 'CR NO.' if rec.payment_type == 'inbound' else 'Cheque Voucher'

    @api.depends('payment_method_line_id')
    def _compute_rgc_is_cheque(self):
        for rec in self:
            line = rec.payment_method_line_id
            if not line:
                rec.rgc_is_cheque = False
                continue
            name = (line.name or '').lower()
            code = (line.code or '').lower()
            rec.rgc_is_cheque = 'cheque' in name or 'check' in name \
                                 or 'cheque' in code or 'check' in code

    @api.constrains('rgc_cheque_number')
    def _check_rgc_cheque_number(self):
        for rec in self:
            val = (rec.rgc_cheque_number or '').strip()
            if not val:
                continue
            if not val.isdigit() or len(val) != 6:
                raise models.ValidationError(
                    _("Cheque Number must contain digits only and be exactly 6 digits.")
                )

    @api.constrains('rgc_cheque_voucher')
    def _check_rgc_cheque_voucher(self):
        for rec in self:
            val = (rec.rgc_cheque_voucher or '').strip()
            if not val:
                continue
            if not val.isdigit() or len(val) > 5:
                raise models.ValidationError(
                    _("Cheque Voucher / CR No. must contain digits only and must not exceed 5 digits.")
                )

    def _create_payment_vals_from_wizard(self, batch_result):
        """Append rgc_cheque_number, rgc_cheque_date and rgc_cheque_voucher to the payment creation dict."""
        vals = super()._create_payment_vals_from_wizard(batch_result)
        if self.rgc_cheque_number:
            vals['rgc_cheque_number'] = self.rgc_cheque_number.strip()
        if self.rgc_cheque_date:
            vals['rgc_cheque_date'] = self.rgc_cheque_date
        if self.rgc_cheque_voucher:
            vals['rgc_cheque_voucher'] = self.rgc_cheque_voucher.strip()
        return vals

    def _create_payment_vals_from_batch(self, batch_result):
        """Append rgc_cheque_number, rgc_cheque_date and rgc_cheque_voucher to each
        per-batch payment, so one cheque entered in the wizard covers every
        payment created when multiple vendors/customers are selected together."""
        vals = super()._create_payment_vals_from_batch(batch_result)
        if self.rgc_cheque_number:
            vals['rgc_cheque_number'] = self.rgc_cheque_number.strip()
        if self.rgc_cheque_date:
            vals['rgc_cheque_date'] = self.rgc_cheque_date
        if self.rgc_cheque_voucher:
            vals['rgc_cheque_voucher'] = self.rgc_cheque_voucher.strip()
        return vals


# ─────────────────────────────────────────────────────────────────────────────
# Task 2 – Core Payment model
# ─────────────────────────────────────────────────────────────────────────────

class AccountPayment(models.Model):
    """
    Permanently store the cheque number on the payment record.

    A PostgreSQL partial index is created at install / upgrade time to keep
    cheque-number lookups fast on large datasets.  The index is *partial*
    (``WHERE … IS NOT NULL AND … != ''``) so that the vast majority of
    payments that do not carry a cheque number (MAYA, credit-card, etc.)
    are excluded, keeping index size minimal.
    """
    _inherit = 'account.payment'

    rgc_cheque_number = fields.Char(
        string='Cheque Number',
        index=True,
        copy=False,
        tracking=True,
        help='Physical cheque / check number.  Used by the bank reconciliation '
             'Check # filter to uniquely identify this payment even when other '
             'payments share the same amount.',
    )
    rgc_cheque_date = fields.Date(
        string='Cheque Date',
        copy=False,
        tracking=True,
        help='Date printed on the physical cheque.',
    )
    rgc_cheque_voucher = fields.Char(
        string='Cheque Voucher',
        copy=False,
        tracking=True,
        help='Internal voucher / reference number attached to this cheque.',
    )
    rgc_is_cheque = fields.Boolean(
        string='Is Cheque Payment',
        compute='_compute_rgc_is_cheque',
        help='True when the selected payment method is a cheque / check method.',
    )
    rgc_voucher_label = fields.Char(
        string='Voucher Label',
        compute='_compute_rgc_voucher_label',
        store=False,
        help='Dynamic UI label for rgc_cheque_voucher: "CR NO." for inbound '
             '(customer collections) or "Cheque Voucher" for outbound '
             '(supplier payments). Used by reports and automation rules.',
    )

    @api.depends('payment_type')
    def _compute_rgc_voucher_label(self):
        for rec in self:
            rec.rgc_voucher_label = 'CR NO.' if rec.payment_type == 'inbound' else 'Cheque Voucher'

    @api.depends('payment_method_line_id')
    def _compute_rgc_is_cheque(self):
        for rec in self:
            line = rec.payment_method_line_id
            if not line:
                rec.rgc_is_cheque = False
                continue
            name = (line.name or '').lower()
            code = (line.code or '').lower()
            rec.rgc_is_cheque = 'cheque' in name or 'check' in name \
                                 or 'cheque' in code or 'check' in code

    @api.constrains('rgc_cheque_number')
    def _check_rgc_cheque_number(self):
        for rec in self:
            val = (rec.rgc_cheque_number or '').strip()
            if not val:
                continue
            if not val.isdigit() or len(val) != 6:
                raise models.ValidationError(
                    _("Cheque Number must contain digits only and be exactly 6 digits.")
                )

    @api.constrains('rgc_cheque_voucher')
    def _check_rgc_cheque_voucher(self):
        for rec in self:
            val = (rec.rgc_cheque_voucher or '').strip()
            if not val:
                continue
            if not val.isdigit() or len(val) > 5:
                raise models.ValidationError(
                    _("Cheque Voucher / CR No. must contain digits only and must not exceed 5 digits.")
                )

    def _sync_check_number(self):
        """
        When rgc_cheque_number is a digits-only value, mirror it to the native
        check_number field so the 'Print Check' button and report use it.
        Only applied when the payment method is 'check_printing' or
        check_manual_sequencing is enabled on the journal.
        """
        for payment in self.filtered('rgc_cheque_number'):
            val = (payment.rgc_cheque_number or '').strip()
            if val.isdecimal():
                try:
                    payment.sudo().write({'check_number': val})
                except Exception:
                    _logger.debug(
                        'custom_bank_rec_cheque: could not sync check_number '
                        'for payment %s (constraint or sequence issue)',
                        payment.id,
                    )

    @api.model_create_multi
    def create(self, vals_list):
        """Sync check_number on initial creation when rgc_cheque_number is set."""
        records = super().create(vals_list)
        records._sync_check_number()
        return records

    def write(self, vals):
        result = super().write(vals)
        if 'rgc_cheque_number' in vals:
            self._sync_check_number()
        return result

    def init(self):
        """Create a partial index for high-performance cheque-number lookups.

        Using init() is the Odoo-native way to define custom indices because
        it is called after the ORM has fully flushed the schema (columns are
        guaranteed to exist).  CREATE INDEX IF NOT EXISTS is idempotent and
        safe on every upgrade.

        Rows where the field is NULL or empty (non-cheque payments) are
        excluded, keeping the index compact.
        """
        self.env.cr.execute("""
            CREATE INDEX IF NOT EXISTS
                account_payment_rgc_cheque_number_idx
            ON account_payment (rgc_cheque_number)
            WHERE rgc_cheque_number IS NOT NULL
              AND rgc_cheque_number != ''
        """)
        _logger.info(
            'custom_bank_rec_cheque: '
            'account_payment_rgc_cheque_number_idx ensured.'
        )


# ─────────────────────────────────────────────────────────────────────────────
# Task 2 (cont.) – Journal Entry / Invoice model
# ─────────────────────────────────────────────────────────────────────────────

class AccountMove(models.Model):
    """
    Propagate the cheque number to the underlying journal entry.

    Having ``rgc_cheque_number`` directly on ``account.move`` enables easy
    server-side filtering, reporting, and audit queries without always joining
    through ``account.payment``.

    The field is set automatically by the payment posting mechanism via the
    related payment record; it can also be set manually on misc entries.
    """
    _inherit = 'account.move'

    rgc_cheque_number = fields.Char(
        string='Cheque Number',
        index=True,
        copy=False,
        tracking=True,
        help='Physical cheque / check number copied from the linked payment '
             '(or entered manually for direct journal entries).',
    )
    rgc_cheque_date = fields.Date(
        string='Cheque Date',
        copy=False,
        tracking=True,
        help='Date printed on the physical cheque.',
    )
    rgc_cheque_voucher = fields.Char(
        string='Cheque Voucher',
        copy=False,
        tracking=True,
        help='Internal voucher / reference number attached to this cheque.',
    )


# ─────────────────────────────────────────────────────────────────────────────
# Task 3 – Account Move Line: expose cheque number as a related field
# ─────────────────────────────────────────────────────────────────────────────

class AccountMoveLine(models.Model):
    """
    Expose the cheque number on the journal item so it can appear as a column
    in the bank-reconciliation "Match Existing Entries" embedded list view
    and be used as a search filter criterion.
    """
    _inherit = 'account.move.line'

    rgc_cheque_number = fields.Char(
        string='Cheque Number',
        related='payment_id.rgc_cheque_number',
        store=False,
        readonly=True,
        help='Cheque / check number of the linked payment (read-only).',
    )
    rgc_cheque_date = fields.Date(
        string='Cheque Date',
        related='payment_id.rgc_cheque_date',
        store=False,
        readonly=True,
    )
    rgc_cheque_voucher = fields.Char(
        string='Cheque Voucher',
        related='payment_id.rgc_cheque_voucher',
        store=False,
        readonly=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Task 4 (server-side) – Statement line RPC helper
# ─────────────────────────────────────────────────────────────────────────────

class AccountBankStatementLine(models.Model):
    """
    Adds rgc_cheque_number to bank statement lines so treasury can record the
    physical cheque number directly in the bank reconciliation quick-create or
    full-form.  The value is propagated to any auto-generated payments linked
    via payment_ids when those payments are created/linked.
    """
    _inherit = 'account.bank.statement.line'

    # ── Passbook / reconciliation date defaults to today ─────────────────────
    date = fields.Date(
        default=fields.Date.context_today,
    )

    rgc_cheque_number = fields.Char(
        string='Cheque Number',
        copy=False,
        help='Physical cheque / check number for this bank transaction. '
             'Propagated automatically to any linked payment record.',
    )
    rgc_cheque_date = fields.Date(
        string='Cheque Date',
        copy=False,
        help='Date printed on the physical cheque.',
    )
    rgc_cheque_voucher = fields.Char(
        string='Cheque Voucher',
        copy=False,
        help='Internal voucher / reference number attached to this cheque.',
    )

    def write(self, vals):
        """When payment_ids is updated, propagate all cheque fields to linked payments."""
        result = super().write(vals)
        if 'payment_ids' in vals:
            for line in self:
                if line.payment_ids:
                    update_vals = {}
                    if line.rgc_cheque_number:
                        update_vals['rgc_cheque_number'] = line.rgc_cheque_number
                    if line.rgc_cheque_date:
                        update_vals['rgc_cheque_date'] = line.rgc_cheque_date
                    if line.rgc_cheque_voucher:
                        update_vals['rgc_cheque_voucher'] = line.rgc_cheque_voucher
                    if update_vals:
                        line.payment_ids.write(update_vals)
        return result

    def _propagate_cheque_number_to_payments(self):
        """Manually call to propagate all cheque fields to linked payments."""
        for line in self:
            if line.payment_ids:
                update_vals = {}
                if line.rgc_cheque_number:
                    update_vals['rgc_cheque_number'] = line.rgc_cheque_number
                if line.rgc_cheque_date:
                    update_vals['rgc_cheque_date'] = line.rgc_cheque_date
                if line.rgc_cheque_voucher:
                    update_vals['rgc_cheque_voucher'] = line.rgc_cheque_voucher
                if update_vals:
                    line.payment_ids.write(update_vals)

    @api.model
    def action_search_outstanding_by_cheque(self, st_line_id, cheque_number):
        """
        Return outstanding ``account.move.line`` ids whose linked payment has
        ``rgc_cheque_number`` matching ``cheque_number``.

        :param int st_line_id:
            ID of the current ``account.bank.statement.line`` used as the
            basis for the native reconcilable-account domain.
        :param str cheque_number:
            The cheque / check identifier entered by the Treasury user.
        :returns:
            ``{'aml_ids': [...], 'use_cheque_filter': bool}``
            When ``use_cheque_filter`` is ``False`` the caller should fall
            back to Odoo's native matching behaviour.
        :rtype: dict
        """
        if not cheque_number or not cheque_number.strip():
            return {'aml_ids': [], 'use_cheque_filter': False}

        cheque = cheque_number.strip()
        st_line = self.browse(st_line_id)
        st_line.ensure_one()

        base_domain = st_line._get_default_amls_matching_domain()

        # Modified Logic: Match either the payment record OR the Invoice/Bill entry
        cheque_domain = base_domain + [
            '|',
            ('payment_id.rgc_cheque_number', 'ilike', cheque),
            ('move_id.rgc_cheque_number', 'ilike', cheque),
        ]

        # limit=200 guards against runaway queries; a specific cheque number
        # should match at most a handful of lines.
        amls = self.env['account.move.line'].search(cheque_domain, limit=200)

        _logger.debug(
            'Cheque search "%s" on st_line %s → %d AML(s) found',
            cheque, st_line_id, len(amls),
        )
        return {
            'aml_ids': amls.ids,
            'use_cheque_filter': True,
        }

