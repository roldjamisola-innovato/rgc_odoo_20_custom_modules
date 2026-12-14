from odoo import models


class AccountReport(models.Model):
    _inherit = 'account.report'

    # ── External IDs for the partner-ledger variant family ────────────────────
    _RGC_CUST_XMLID = 'custom_customer_vendor_ledger.customer_ledger_report'
    _RGC_VEND_XMLID = 'custom_customer_vendor_ledger.vendor_ledger_report'
    _RGC_PART_XMLID = 'account_reports.partner_ledger_report'
    _RGC_STMT_XMLID = 'account_reports.customer_statement_report'

    # ── Internal helper ───────────────────────────────────────────────────────
    def _rgc_ref_id(self, xmlid):
        rec = self.env.ref(xmlid, raise_if_not_found=False)
        return rec.id if rec else None

    def _rgc_resolve_ids(self):
        return (
            self._rgc_ref_id(self._RGC_CUST_XMLID),
            self._rgc_ref_id(self._RGC_VEND_XMLID),
            self._rgc_ref_id(self._RGC_PART_XMLID),
            self._rgc_ref_id(self._RGC_STMT_XMLID),
        )

    # ── get_options wrapper ───────────────────────────────────────────────────
    def get_options(self, previous_options):
        """
        Pre-seed rgc_context into previous_options BEFORE Odoo's reroute
        mechanism spreads {**previous_options} into variant_options.

        Odoo's reroute (get_options lines ~80-90) only explicitly forwards:
            selected_variant_id, selected_section_id,
            variants_source_id, sections_source_id
        but first does variant_options = {**previous_options}, so any key we
        inject here will survive the reroute naturally.

        Without this, a cold start (empty sessionStorage) loses rgc_context
        before the variant report's _init_options_variants even runs.

        Derivation priority:
          1. previous_options already has rgc_context → keep it unchanged.
          2. previous_options.selected_variant_id is a primary RGC ID → derive.
          3. previous_options.account_type hints receivable/payable → derive.
        """
        if not previous_options.get('rgc_context'):
            cust_id, vend_id, part_id, _stmt_id = self._rgc_resolve_ids()
            prev_svid = previous_options.get('selected_variant_id')

            if prev_svid == cust_id:
                previous_options = dict(previous_options, rgc_context='customer')
            elif prev_svid == vend_id:
                previous_options = dict(previous_options, rgc_context='vendor')
            elif prev_svid == part_id:
                previous_options = dict(previous_options, rgc_context='partner')
            else:
                # Last-resort: infer from account_type carried over from JS
                acct_type = previous_options.get('account_type') or []
                ids = [a.get('id', '') for a in acct_type if isinstance(a, dict)]
                if ids and all('receivable' in aid for aid in ids):
                    previous_options = dict(previous_options, rgc_context='customer')
                elif ids and all('payable' in aid for aid in ids):
                    previous_options = dict(previous_options, rgc_context='vendor')

        return super().get_options(previous_options)

    def _init_options_variants(self, options, previous_options):
        """
        Restrict and rename available_variants per RGC context.

        Context detection uses FOUR layers in priority order so it survives
        every reload path Odoo 18 can take:

        Layer 1 — Current selected_variant_id is a primary RGC report.
                  Entry point: user opened the report from a menu.

        Layer 2 — Inherited rgc_context from previous_options.
                  Covers normal variant-switch reloads and post-reroute calls
                  where {**previous_options} was spread into variant_options
                  (including the rgc_context pre-seeded by get_options above).

        Layer 3 — previous_options['selected_variant_id'] was a primary report.
                  Handles filterVariant() edge where sections_source_id is set
                  to the secondary variant's ID, causing get_options to be
                  called on the secondary report directly.

        Layer 4 — previous_options['account_type'] hints receivable/payable.
                  Cold-start fallback when sessionStorage is fully empty.

        Resulting dropdown per context:
          customer → Customer Ledger | Customer SOA    | Follow-Up Report
          vendor   → Vendor Ledger   | Vendor Statement
          partner  → Customer/Vendor | Customer Statement | Follow-Up Report
        """
        super()._init_options_variants(options, previous_options)

        if not options.get('available_variants'):
            return

        cust_id, vend_id, part_id, stmt_id = self._rgc_resolve_ids()
        primary_ids = {i for i in (cust_id, vend_id, part_id) if i}
        current_id = options.get('selected_variant_id')

        # ── Layer 1: primary report is active right now ───────────────────────
        if current_id == cust_id:
            ctx = 'customer'
        elif current_id == vend_id:
            ctx = 'vendor'
        elif current_id == part_id:
            ctx = 'partner'

        # ── Layer 2: inherited from session / reroute spread ─────────────────
        elif previous_options.get('rgc_context'):
            ctx = previous_options['rgc_context']

        # ── Layer 3: infer from what was previously selected ─────────────────
        elif previous_options.get('selected_variant_id') == cust_id:
            ctx = 'customer'
        elif previous_options.get('selected_variant_id') == vend_id:
            ctx = 'vendor'
        elif previous_options.get('selected_variant_id') == part_id:
            ctx = 'partner'

        # ── Layer 4: infer from account_type carried in previous_options ──────
        else:
            acct_type = previous_options.get('account_type') or []
            ids = [a.get('id', '') for a in acct_type if isinstance(a, dict)]
            if ids and all('receivable' in aid for aid in ids):
                ctx = 'customer'
            elif ids and all('payable' in aid for aid in ids):
                ctx = 'vendor'
            else:
                # No RGC context — unrelated report, leave untouched
                return

        # Persist context so it flows into every subsequent reload cycle
        options['rgc_context'] = ctx

        # ── Apply filtering + renaming ────────────────────────────────────────
        if ctx == 'customer':
            result = []
            for v in options['available_variants']:
                vid = v['id']
                if vid == cust_id:
                    result.append({**v, 'name': 'Customer Ledger'})
                elif vid == stmt_id:
                    result.append({**v, 'name': 'Customer SOA'})
                elif vid not in primary_ids:
                    # Follow-Up Report and any future variants pass through
                    result.append(v)
            options['available_variants'] = result

        elif ctx == 'vendor':
            result = []
            for v in options['available_variants']:
                vid = v['id']
                if vid == vend_id:
                    result.append({**v, 'name': 'Vendor Ledger'})
                elif vid == stmt_id:
                    result.append({**v, 'name': 'Vendor Statement'})
                # Exclude Partner, Customer Ledger, Follow-Up
            options['available_variants'] = result

        elif ctx == 'partner':
            result = []
            for v in options['available_variants']:
                vid = v['id']
                if vid == part_id:
                    result.append({**v, 'name': 'Customer/Vendor'})
                elif vid in (cust_id, vend_id):
                    pass  # hide our custom ledgers from Partner Ledger dropdown
                else:
                    result.append(v)  # Customer Statement, Follow-Up unchanged
            options['available_variants'] = result

    # ── Journal filtering by context (sequence 80, after journals populated) ──
    def _init_options_journals(self, options, previous_options, **kwargs):
        """
        Strip journals that do not belong to the active RGC ledger context.

        CRITICAL: This MUST run here (sequence 80) — not in _init_options_variants
        (sequence 15) — because options['journals'] is empty until this
        initializer populates it. Any filtering placed in _init_options_variants
        is a no-op for journals.

        By this point, options['rgc_context'] has already been set (seq 15),
        so we can safely read it.

        customer context → keep sale, bank, cash  (drop purchase / vendor bills)
        vendor  context → keep purchase, bank, cash  (drop sale / customer invoices)
        partner context → keep all journals unchanged
        """
        super()._init_options_journals(options, previous_options, **kwargs)

        ctx = options.get('rgc_context')
        if not ctx or not options.get('journals'):
            return

        if ctx == 'customer':
            # Drop Vendor Bills / Purchase journals — irrelevant in customer AR
            options['journals'] = [
                j for j in options['journals']
                if j.get('model') != 'account.journal' or j.get('type') != 'purchase'
            ]

        elif ctx == 'vendor':
            # Drop Customer Invoice / Sale journals — irrelevant in vendor AP
            options['journals'] = [
                j for j in options['journals']
                if j.get('model') != 'account.journal' or j.get('type') != 'sale'
            ]

    # -- Account-type filter scoping (sequence ~200, after variants at 15) -----
    def _init_options_account_type(self, options, previous_options):
        """
        After Odoo populates options['account_type'], strip entries that do not
        belong to the active RGC ledger context.

        The native customer_statement_report uses filter_account_type='both',
        which exposes all four choices (Receivable, Non Trade Receivable,
        Payable, Non Trade Payable) even when accessed from the Customer Ledger
        menu.  This override enforces strict data isolation:

        customer context -> keep receivable entries only  (drop payable)
        vendor  context -> keep payable entries only  (drop receivable)
        partner context -> keep all entries unchanged

        _init_options_account_type runs at default sequence ~200, which is well
        after _init_options_variants (seq 15), so options['rgc_context'] is
        always available here.
        """
        super()._init_options_account_type(options, previous_options)

        ctx = options.get('rgc_context')
        if not ctx or not options.get('account_type'):
            return

        if ctx == 'customer':
            # Keep only receivable-family entries
            options['account_type'] = [
                a for a in options['account_type']
                if 'receivable' in a.get('id', '')
            ]

        elif ctx == 'vendor':
            # Keep only payable-family entries
            options['account_type'] = [
                a for a in options['account_type']
                if 'payable' in a.get('id', '')
            ]