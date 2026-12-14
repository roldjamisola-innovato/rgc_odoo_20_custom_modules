{
    'name': 'RGC Bank Rec Cheque Matching',
    'version': '20.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': (
        'Adds a dedicated Cheque Number field to payments and the bank '
        'reconciliation screen so treasury can isolate "In Payment" records '
        'by check number even when multiple vendors share identical amounts.'
    ),
    'description': """
RGC Custom – Bank Reconciliation Cheque Matching
=================================================

Problem solved
--------------
When two vendors have open bills for identical amounts, Odoo's native bank
reconciliation auto-match picks any one of them.  Treasury staff who manually
issued numbered cheques need to match the *specific* payment, not just any
payment with the same amount.

What this module adds
---------------------
* **rgc_cheque_number field** – A clean ``Char`` field (no x_studio_ prefix)
  added to ``account.payment.register`` (wizard), ``account.payment``, and
  ``account.move``.  A PostgreSQL partial index is created automatically if
  the column exists, keeping lookups fast even on large datasets.

* **Pay wizard** – The "Cheque Number" input appears directly below the
  "Memo" field in the Register Payment popup.  The value is forwarded to the
  final ``account.payment`` record via an override of
  ``_create_payment_vals_from_wizard``.

* **Memo → Reference rename** – The native ``payment_ref`` / ``communication``
  field is relabelled "Reference" across all bank-reconciliation views
  (list, full form, quick-create popup) to distinguish it from the cheque#.

* **Check # filter on reconciliation dashboard** – A "Check #" search bar is
  injected above the "Match Existing Entries" outstanding-AML panel.  Typing
  a cheque number and pressing Search (or Enter) narrows the domain to
  ``payment_id.rgc_cheque_number = <value>``, isolating the exact record.
  Clearing the input falls back to Odoo's native matching behaviour with
  zero performance overhead.
    """,
    'author': 'RGC Group',
    'depends': ['account', 'account_accountant', 'account_check_printing'],
    'data': [
        'security/ir.access.csv',
        'views/bank_rec_views_inherit.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'custom_bank_rec_cheque/static/src/xml/bank_rec_patch.xml',
            'custom_bank_rec_cheque/static/src/js/bank_rec_patch.js',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
