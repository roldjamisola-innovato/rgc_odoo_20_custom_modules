# -*- coding: utf-8 -*-


def _post_init_hook(env):
    """Position 'Sales Invoice No.' column immediately after 'communication'
    in the General Ledger report, regardless of the auto-assigned sequences."""
    gl_report = env.ref('account_reports.general_ledger_report', raise_if_not_found=False)
    if not gl_report:
        return

    comm_col = env['account.report.column'].search([
        ('report_id', '=', gl_report.id),
        ('expression_label', '=', 'communication'),
    ], limit=1)
    if not comm_col:
        return

    our_col = env.ref(
        'custom_general_ledger.gl_column_sales_invoice_no',
        raise_if_not_found=False,
    )
    if not our_col:
        return

    comm_seq = comm_col.sequence

    # Shift every column that currently sits after 'communication' up by 1
    # so our new column slots in cleanly between them.
    later_cols = env['account.report.column'].search([
        ('report_id', '=', gl_report.id),
        ('sequence', '>', comm_seq),
        ('id', '!=', our_col.id),
    ])
    for col in later_cols:
        col.sequence += 1

    our_col.sequence = comm_seq + 1
