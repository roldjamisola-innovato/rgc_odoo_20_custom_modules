{
    'name': 'Bank Reconciliation – Customer/Vendor Label',
    'version': '20.0.1.0.0',
    'summary': 'Renames "Partner" to "Customer / Vendor" in bank reconciliation screens',
    'description': """
        In all bank reconciliation and matching screens the generic label
        "Partner" is replaced with "Customer / Vendor" so users immediately
        understand the field refers to either a customer or a vendor.

        Affected areas:
        - Bank reconciliation widget transaction-detail form (OWL label)
        - Bank statement lines list / form / search views
        - Journal items matching list / search views
        - Journal items reconcile search view (Group By filter)
    """,
    'author': 'Custom',
    'category': 'Accounting/Accounting',
    'depends': ['account_accountant'],
    'data': [
        'views/bank_rec_views_inherit.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'custom_recon_partner_label/static/src/bank_rec_form_patch.xml',
            'custom_recon_partner_label/static/src/bank_rec_kanban_patch.js',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
