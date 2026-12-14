# -*- coding: utf-8 -*-

import logging
from datetime import date as _date

from odoo import models


_logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Fixed column layout for the Aged Receivable XLSX flat export.
# Each entry: (header_label, expression_label, is_numeric)
# ---------------------------------------------------------------------------
_AR_XLSX_COLUMNS = [
    ('Warehouse',         'doc_code',         False),
    ('Invoice Date',      'invoice_date',      False),
    ('Sales Invoice No.', 'sales_invoice_no',  False),
    ('Invoice Ref',       'invoice_ref',       False),
    ('Payment Terms',     'payment_terms',     False),
    ('Due Date',          'due_date',          False),
    ('Days Passed',       'days_passed',       False),
    ('Status',            'status',            False),
    ('Sales Agent',       'customer_tags',     False),
    ('Customer',          'customer_name',     False),
    ('Current Date',      'period0',           True),
    ('1-30',              'period1',           True),
    ('31-60',             'period2',           True),
    ('61-90',             'period3',           True),
    ('91-120',            'period4',           True),
    ('Older',             'period5',           True),
    ('Total',             'total',             True),
]


# ============================================================================
#  Custom column postprocessor (UI / on-screen rendering)
# ============================================================================

class AgedPartnerBalanceCustomHandlerInherit(models.AbstractModel):
    _inherit = 'account.aged.partner.balance.report.handler'

    def _custom_line_postprocessor(self, report, options, lines):
        """Fill custom columns on rendered lines.

        Odoo's aged receivable engine builds `line['columns']` for the UI.
        Extra keys in intermediate result dicts are ignored, so we inject our
        values here, at the final rendering stage.
        """
        lines = super()._custom_line_postprocessor(report, options, lines)

        option_columns = (options or {}).get('columns') or []

        def _norm(s):
            return (s or '').strip().casefold()

        def _find_col_idx(expression_label, fallback_names=()):
            idx = next((i for i, c in enumerate(option_columns) if c.get('expression_label') == expression_label), None)
            if idx is not None:
                return idx
            fallback_norm = {_norm(n) for n in (fallback_names or ()) if n}
            if not fallback_norm:
                return None
            return next(
                (
                    i
                    for i, c in enumerate(option_columns)
                    if _norm(c.get('name')) in fallback_norm
                ),
                None,
            )

        idx_doc         = _find_col_idx('doc_code',         fallback_names=('Warehouse', 'Doc Code'))
        idx_customer    = _find_col_idx('customer_name',    fallback_names=('Customer', 'Partners'))
        idx_sales       = _find_col_idx('sales_invoice_no', fallback_names=('Sales Invoice No', 'Sales Invoice No.'))
        idx_inv_ref     = _find_col_idx('invoice_ref',      fallback_names=('Invoice Ref',))
        idx_tags        = _find_col_idx('customer_tags',    fallback_names=('Sales Agent', 'Customer Tags'))
        idx_terms       = _find_col_idx('payment_terms',    fallback_names=('Payment Terms',))
        idx_due         = _find_col_idx('due_date',         fallback_names=('Due Date',))
        idx_days_passed = _find_col_idx('days_passed',      fallback_names=('Days Passed',))
        idx_status      = _find_col_idx('status',           fallback_names=('Status',))
        idx_total       = _find_col_idx('total',            fallback_names=('Total',))
        # Build a list of period-bucket column indices for summing into Total
        _period_expr_labels = ('period0', 'period1', 'period2', 'period3', 'period4', 'period5')
        idx_periods = [_find_col_idx(p) for p in _period_expr_labels]

        if all(i is None for i in (idx_doc, idx_customer, idx_sales, idx_inv_ref, idx_tags,
                                   idx_terms, idx_due, idx_days_passed, idx_status)):
            return lines

        _logger.info(
            "Aged Receivable custom columns idx: customer=%s sales=%s tags=%s "
            "terms=%s due=%s days_passed=%s status=%s order=%s",
            idx_customer, idx_sales, idx_tags, idx_terms, idx_due,
            idx_days_passed, idx_status,
            [c.get('expression_label') for c in option_columns],
        )

        if idx_customer is not None:
            _logger.info("Aged Receivable customer column meta: %s", option_columns[idx_customer])

        # ------------------------------------------------------------------
        # Collect record IDs
        # ------------------------------------------------------------------
        aml_ids     = []
        partner_ids = []
        for line in lines:
            try:
                model, model_id = report._get_model_info_from_id(line.get('id'))
            except Exception:
                continue
            if model == 'account.move.line' and isinstance(model_id, int):
                aml_ids.append(model_id)
            elif model == 'res.partner' and isinstance(model_id, int):
                partner_ids.append(model_id)

        # ------------------------------------------------------------------
        # Build aml_map  {aml_id: (customer_name, sales_inv_no, tags_str,
        #                           payment_term, warehouse, date_due)}
        # ------------------------------------------------------------------
        aml_map = {}
        if aml_ids:
            amls      = self.env['account.move.line'].browse(list(set(aml_ids))).exists()
            moves     = amls.mapped('move_id')
            partners  = amls.mapped('partner_id')
            companies = moves.mapped('company_id')

            moves.read(['name', 'x_studio_sales_invoice_no', 'x_studio_si_code',
                        'invoice_payment_term_id', 'company_id', 'journal_id'])
            companies.read(['name', 'shortname'])
            moves.mapped('invoice_payment_term_id').read(['name'])
            partners.read(['name', 'category_id'])
            amls.read(['date_maturity'])

            for aml in amls:
                move    = aml.move_id
                partner = aml.partner_id

                customer_name = partner.display_name or partner.name or ''

                raw_inv_no = getattr(move, 'x_studio_sales_invoice_no', '') or ''
                si_code    = getattr(move, 'x_studio_si_code', '') or ''
                if si_code or raw_inv_no:
                    sales_inv_no = f"{si_code}{raw_inv_no}".replace('-', '').strip()
                else:
                    sales_inv_no = ''

                payment_term = (move.invoice_payment_term_id.display_name
                                if move.invoice_payment_term_id else '')
                date_due  = aml.date_maturity or None
                tags_str  = ', '.join(partner.category_id.mapped('name'))

                # Warehouse resolution
                warehouse  = move.company_id.shortname or ''
                warehouses = move.invoice_line_ids.mapped('sale_line_ids.order_id.warehouse_id')
                if warehouses:
                    warehouse = warehouses[0].code or warehouse
                journal_name = move.journal_id.name or ''
                if 'Delivery' in journal_name or 'DR' in journal_name:
                    warehouse = 'DR'

                invoice_ref = move.name or ''

                aml_map[aml.id] = (customer_name, sales_inv_no, tags_str,
                                   payment_term, warehouse, date_due, invoice_ref)

        # ------------------------------------------------------------------
        # Build partner_map  {partner_id: (name, tags_str)}
        # ------------------------------------------------------------------
        partner_map = {}
        if partner_ids:
            partners = self.env['res.partner'].browse(list(set(partner_ids))).exists()
            partners.read(['name', 'category_id'])
            for partner in partners:
                tags_str = ', '.join(partner.category_id.mapped('name'))
                partner_map[partner.id] = (partner.display_name or partner.name or '', tags_str)

        # ------------------------------------------------------------------
        # Inject values into rendered lines
        # ------------------------------------------------------------------
        def _ensure_columns_len(cols, length):
            if len(cols) < length:
                cols.extend({} for _ in range(length - len(cols)))

        filled        = 0
        logged_sample = False

        for line in lines:
            cols = line.get('columns')
            if not isinstance(cols, list):
                continue

            try:
                model, model_id = report._get_model_info_from_id(line.get('id'))
            except Exception:
                continue

            customer_name = sales_inv_no = tags_str = payment_term = doc_code = date_due = invoice_ref = None

            if model == 'account.move.line' and model_id in aml_map:
                customer_name, sales_inv_no, tags_str, payment_term, doc_code, date_due, invoice_ref = aml_map[model_id]
            elif model == 'res.partner' and model_id in partner_map:
                customer_name, tags_str = partner_map[model_id]
                sales_inv_no = payment_term = invoice_ref = ''
                date_due = None
            else:
                continue

            present_indexes = [i for i in (idx_doc, idx_customer, idx_sales, idx_inv_ref,
                                            idx_tags, idx_terms, idx_due, idx_days_passed, idx_status)
                                if i is not None]
            if not present_indexes:
                continue
            _ensure_columns_len(cols, max(present_indexes) + 1)

            if idx_doc is not None:
                cols[idx_doc] = {
                    **(cols[idx_doc] or {}),
                    'name': doc_code or '', 'no_format': doc_code or '',
                    'figure_type': 'string', 'is_zero': not bool((doc_code or '').strip()),
                }
            if idx_customer is not None:
                cols[idx_customer] = {
                    **(cols[idx_customer] or {}),
                    'name': customer_name or '', 'no_format': customer_name or '',
                    'figure_type': 'string', 'is_zero': not bool((customer_name or '').strip()),
                }
            if idx_sales is not None:
                cols[idx_sales] = {
                    **(cols[idx_sales] or {}),
                    'name': sales_inv_no or '', 'no_format': sales_inv_no or '',
                    'figure_type': 'string', 'is_zero': not bool((sales_inv_no or '').strip()),
                }
            if idx_inv_ref is not None:
                cols[idx_inv_ref] = {
                    **(cols[idx_inv_ref] or {}),
                    'name': invoice_ref or '', 'no_format': invoice_ref or '',
                    'figure_type': 'string', 'is_zero': not bool((invoice_ref or '').strip()),
                }
            if idx_tags is not None:
                cols[idx_tags] = {
                    **(cols[idx_tags] or {}),
                    'name': tags_str or '', 'no_format': tags_str or '',
                    'figure_type': 'string', 'is_zero': not bool((tags_str or '').strip()),
                }
            if idx_terms is not None:
                cols[idx_terms] = {
                    **(cols[idx_terms] or {}),
                    'name': payment_term or '', 'no_format': payment_term or '',
                    'figure_type': 'string', 'is_zero': not bool((payment_term or '').strip()),
                }
            if idx_due is not None:
                cols[idx_due] = {
                    **(cols[idx_due] or {}),
                    'name': report.format_value(options, date_due, figure_type='date') if date_due else '',
                    'no_format': date_due,
                    'figure_type': 'date', 'is_zero': not bool(date_due),
                }

            # --- AR Interactive Headers: Days Passed & Status ---
            # Only compute for individual invoice lines; leave partner rows blank.
            if model == 'account.move.line' and date_due is not None:
                today = _date.today()
                due     = date_due if isinstance(date_due, _date) else _date.fromisoformat(str(date_due))
                delta   = (today - due).days
                overdue = today > due

                days_passed_str = f"{max(delta, 0)} days   "
                status_str      = "Overdue" if overdue else "Not yet due"
                status_color    = "color: #D32F2F;" if overdue else "color: #388E3C;"

                if idx_days_passed is not None:
                    cols[idx_days_passed] = {
                        **(cols[idx_days_passed] or {}),
                        'name': days_passed_str, 'no_format': days_passed_str,
                        'figure_type': 'string', 'is_zero': False,
                    }
                if idx_status is not None:
                    cols[idx_status] = {
                        **(cols[idx_status] or {}),
                        'name': status_str, 'no_format': status_str,
                        'figure_type': 'string', 'is_zero': False,
                        'style': status_color,
                    }
            else:
                # Partner / total rows -> blank both cells
                for idx in (idx_days_passed, idx_status):
                    if idx is not None:
                        cols[idx] = {
                            **(cols[idx] or {}),
                            'name': '', 'no_format': '',
                            'figure_type': 'string', 'is_zero': True,
                        }
            # --- end AR Interactive Headers ---

            # --- Compute Total for AML lines ---
            # Odoo only sets the total cell on parent/summary rows. For individual
            # invoice lines we sum the six period buckets that the core engine
            # already placed in cols.
            if model == 'account.move.line' and idx_total is not None:
                bucket_sum = 0.0
                for p_idx in idx_periods:
                    if p_idx is not None and p_idx < len(cols):
                        cell = cols[p_idx] or {}
                        raw = cell.get('no_format')
                        if raw is None:
                            raw = cell.get('name', 0)
                        try:
                            bucket_sum += float(raw)
                        except (TypeError, ValueError):
                            pass
                cols[idx_total] = {
                    **(cols[idx_total] or {}),
                    'name': report.format_value(options, bucket_sum, figure_type='monetary'),
                    'no_format': bucket_sum,
                    'figure_type': 'monetary',
                    'is_zero': bucket_sum == 0.0,
                }
            # --- end Compute Total ---

            if not logged_sample:
                _logger.info(
                    "Aged Receivable sample fill: line_id=%s model=%s model_id=%s "
                    "customer_name=%r sales_invoice_no=%r customer_tags=%r "
                    "payment_terms=%r due_date=%r",
                    line.get('id'), model, model_id, customer_name,
                    sales_inv_no, tags_str, payment_term, date_due,
                )
                logged_sample = True

            filled += 1

        _logger.info('Aged Receivable: filled custom columns on %s lines', filled)
        return lines


# ============================================================================
#  Custom XLSX flat export for Aged Receivable
# ============================================================================

class AgedReceivableXlsxExport(models.Model):
    _inherit = 'account.report'

    def _inject_report_into_xlsx_sheet(self, options, workbook, sheet):
        """Override XLSX generation for the Aged Receivable report only.

        Produces a clean, flat data table:
          - Partner summary rows are stripped; only account.move.line rows remain.
          - Columns are reordered to the fixed layout defined in _AR_XLSX_COLUMNS.
          - Numeric aging bucket values are written as raw floats.
          - Status cells are color-coded (red = Overdue, green = Not yet due).
        """
        try:
            aged_rec_report = self.env.ref('account_reports.aged_receivable_report')
        except Exception:
            return super()._inject_report_into_xlsx_sheet(options, workbook, sheet)

        if self.id != aged_rec_report.id:
            return super()._inject_report_into_xlsx_sheet(options, workbook, sheet)

        self._inject_aged_receivable_flat_xlsx(options, workbook, sheet)

    # ------------------------------------------------------------------
    def _inject_aged_receivable_flat_xlsx(self, options, workbook, sheet):
        """Write the flat Aged Receivable XLSX sheet."""

        fonts = self._get_xlsx_export_fonts()

        # ---- xlsxwriter formats ------------------------------------------
        _base = {'font_name': 'Lato', 'font_size': 11}

        fmt_header = workbook.add_format({
            **_base, 'bold': True, 'bg_color': '#1F4E79', 'font_color': '#FFFFFF',
            'border': 1, 'text_wrap': True, 'align': 'center', 'valign': 'vcenter',
        })
        fmt_text = workbook.add_format({
            **_base, 'font_color': '#333333', 'border': 1,
        })
        fmt_date = workbook.add_format({
            **_base, 'font_color': '#333333', 'border': 1,
            'num_format': 'yyyy-mm-dd', 'align': 'left',
        })
        fmt_number = workbook.add_format({
            **_base, 'font_color': '#333333', 'border': 1,
            'num_format': '#,##0.00',
        })
        fmt_overdue = workbook.add_format({
            **_base, 'font_color': '#D32F2F', 'bold': True, 'border': 1,
        })
        fmt_not_due = workbook.add_format({
            **_base, 'font_color': '#388E3C', 'bold': True, 'border': 1,
        })

        # ---- Build expression_label -> column-index map from options ------
        option_columns = options.get('columns') or []
        col_idx = {}
        for i, col in enumerate(option_columns):
            lbl = col.get('expression_label')
            if lbl and lbl not in col_idx:
                col_idx[lbl] = i

        # Fallback: locate 'total' by name when expression_label is absent.
        # If still not found, mark as None so the write loop sums period0-period5.
        if 'total' not in col_idx:
            for i, col in enumerate(option_columns):
                if (col.get('name') or '').strip().casefold() == 'total':
                    col_idx['total'] = i
                    break

        _PERIOD_LABELS = ('period0', 'period1', 'period2', 'period3', 'period4', 'period5')

        _logger.info("AR XLSX col_idx map: %s", col_idx)
        _logger.info("AR XLSX option_columns full: %s",
                     [(c.get('expression_label'), c.get('name')) for c in option_columns])

        # ---- Helpers ---------------------------------------------------------
        def _col_str_value(line_cols, expr_label):
            """Return the display string for a text/date column."""
            idx = col_idx.get(expr_label)
            if idx is None or idx >= len(line_cols):
                return ''
            cell = line_cols[idx] or {}
            return str(cell.get('name') or '')

        def _col_num_value(line_cols, expr_label):
            """Return a float for a numeric/monetary column, or 0.0."""
            idx = col_idx.get(expr_label)
            if idx is None or idx >= len(line_cols):
                return 0.0
            cell = line_cols[idx] or {}
            raw = cell.get('no_format')
            if raw is None:
                raw = cell.get('name', 0)
            try:
                return float(raw)
            except (TypeError, ValueError):
                return 0.0

        def write_cell(x, y, value, fmt, is_datetime=False):
            self._set_xlsx_cell_sizes(sheet, fonts, x, y, value, fmt, False)
            if is_datetime:
                sheet.write_datetime(y, x, value, fmt)
            else:
                sheet.write(y, x, value, fmt)

        # ---- Fetch & filter lines -------------------------------------------
        print_mode_self = self.with_context(no_format=True)
        all_lines = self._filter_out_folded_children(
            print_mode_self._get_lines(options)
        )

        aml_lines = []
        for line in all_lines:
            try:
                model, _ = self._get_model_info_from_id(line.get('id'))
            except Exception:
                continue
            if model == 'account.move.line':
                aml_lines.append(line)

        # Log first aml line columns for diagnosis
        if aml_lines:
            _logger.info("AR XLSX sample aml line columns (len=%d): %s",
                         len(aml_lines[0].get('columns') or []),
                         (aml_lines[0].get('columns') or []))

        _logger.info("AR XLSX flat export: %d aml lines (of %d total)",
                     len(aml_lines), len(all_lines))

        # ---- Set column widths -----------------------------------------------
        col_widths = [10, 12, 18, 16, 15, 12, 12, 13, 18, 28, 13, 10, 10, 10, 10, 10, 13]
        for col_pos, width in enumerate(col_widths):
            sheet.set_column(col_pos, col_pos, width)
        sheet.set_row(0, 32)   # taller header row

        # ---- Write header row (row 0) ----------------------------------------
        for x, (header, _expr, _is_num) in enumerate(_AR_XLSX_COLUMNS):
            write_cell(x, 0, header, fmt_header)

        # ---- Write data rows -------------------------------------------------
        for y_offset, line in enumerate(aml_lines, start=1):
            line_cols = line.get('columns') or []

            for x, (_, expr_label, is_numeric) in enumerate(_AR_XLSX_COLUMNS):
                if is_numeric:
                    if expr_label == 'total':
                        # Always compute Total as the sum of all six period buckets.
                        # The aged receivable engine does not reliably expose a
                        # pre-computed 'total' cell with a numeric no_format value.
                        val = sum(_col_num_value(line_cols, p) for p in _PERIOD_LABELS)
                    else:
                        val = _col_num_value(line_cols, expr_label)
                    write_cell(x, y_offset, val, fmt_number)
                elif expr_label == 'status':
                    val = _col_str_value(line_cols, expr_label)
                    fmt = fmt_overdue if val == 'Overdue' else fmt_not_due
                    write_cell(x, y_offset, val, fmt)
                elif expr_label in ('invoice_date', 'due_date'):
                    val = _col_str_value(line_cols, expr_label)
                    write_cell(x, y_offset, val, fmt_date)
                else:
                    val = _col_str_value(line_cols, expr_label)
                    write_cell(x, y_offset, val, fmt_text)

        _logger.info("AR XLSX flat export complete: %d data rows written", len(aml_lines))
