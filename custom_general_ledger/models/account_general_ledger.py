# -*- coding: utf-8 -*-
import logging

from odoo import models

_logger = logging.getLogger(__name__)


class GeneralLedgerReportHandlerInherit(models.AbstractModel):
    _inherit = 'account.general.ledger.report.handler'

    def _custom_line_postprocessor(self, report, options, lines):
        lines = super()._custom_line_postprocessor(report, options, lines)

        option_columns = (options or {}).get('columns') or []

        idx_sales = next(
            (i for i, c in enumerate(option_columns)
             if c.get('expression_label') == 'sales_invoice_no'),
            None,
        )
        if idx_sales is None:
            return lines

        # ── Collect AML IDs from rendered lines ────────────────────────────
        aml_ids = []
        for line in lines:
            try:
                model, model_id = report._get_model_info_from_id(line.get('id'))
            except Exception:
                continue
            if model == 'account.move.line' and isinstance(model_id, int):
                aml_ids.append(model_id)

        if not aml_ids:
            return lines

        # ── Build {aml_id: sales_invoice_no} map ───────────────────────────
        aml_map = {}
        amls = self.env['account.move.line'].browse(list(set(aml_ids))).exists()
        moves = amls.mapped('move_id')
        moves.read(['x_studio_sales_invoice_no', 'x_studio_si_code'])

        for aml in amls:
            move = aml.move_id
            raw_inv_no = getattr(move, 'x_studio_sales_invoice_no', '') or ''
            si_code = getattr(move, 'x_studio_si_code', '') or ''
            if si_code or raw_inv_no:
                sales_inv_no = f"{si_code}{raw_inv_no}".replace('-', '').strip()
            else:
                sales_inv_no = ''
            aml_map[aml.id] = sales_inv_no

        # ── Inject into rendered lines ──────────────────────────────────────
        for line in lines:
            cols = line.get('columns')
            if not isinstance(cols, list):
                continue
            try:
                model, model_id = report._get_model_info_from_id(line.get('id'))
            except Exception:
                continue
            if model != 'account.move.line' or model_id not in aml_map:
                continue

            sales_inv_no = aml_map[model_id]
            if len(cols) <= idx_sales:
                cols.extend({} for _ in range(idx_sales - len(cols) + 1))
            cols[idx_sales] = {
                **(cols[idx_sales] or {}),
                'name': sales_inv_no,
                'no_format': sales_inv_no,
                'figure_type': 'string',
                'is_zero': not bool(sales_inv_no.strip()),
            }

        return lines
