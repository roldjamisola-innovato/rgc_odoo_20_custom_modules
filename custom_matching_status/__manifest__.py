# -*- coding: utf-8 -*-
{
    'name': 'Custom Matching Status',
    'version': '20.0.1.0.0',
    'summary': 'Matching Status badge on Customer Invoices and Vendor Bills',
    'description': """
        Adds a computed 'Matching Status' selection field (Matched / Unmatched /
        Adjusted) to account.move.

        Customer Invoices (out_invoice)
        --------------------------------
        Compares the total invoiced quantity (invoice lines linked to a Sales
        Order) against the total delivered quantity (qty_delivered on the SO
        lines, driven by validated stock delivery orders).

        Vendor Bills (in_invoice)
        --------------------------
        Compares the total billed quantity (bill lines linked to a Purchase
        Order) against the total received quantity (qty_received on the PO
        lines, driven by validated warehouse receipts).

        Status rules
        ------------
        * matched   – quantities are equal (tolerance < 0.001).
        * unmatched – there is a discrepancy AND no Credit Note covers it.
        * adjusted  – there is a discrepancy BUT an active Credit Note exists
                      on the same move (reversing the difference).

        UI
        --
        A badge column is inserted next to the invoice/bill number in the
        Customer Invoice and Vendor Bill list views.  The entire row is also
        coloured red when the status is 'unmatched' and blue when 'adjusted'.
    """,
    'author': 'Custom Development',
    'category': 'Accounting/Accounting',
    'depends': [
        'account',        # account.move, account.move.line
        'sale_stock',     # sale_line_ids on aml; qty_delivered on sale.order.line
        'purchase_stock', # purchase_line_id on aml; qty_received on purchase.order.line
    ],
    'data': [
        'security/ir.access.csv',
        'data/cron_data.xml',
        'views/account_move_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
