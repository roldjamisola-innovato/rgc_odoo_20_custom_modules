{
    'name': 'Customer & Vendor Ledger',
    'version': '20.0.1.0.0',
    'summary': 'Splits Partner Ledger into separate Customer Ledger and Vendor Ledger views',
    'description': "Adds Customer Ledger and Vendor Ledger reports alongside the original Partner Ledger.",
    'author': 'Custom',
    'category': 'Accounting/Accounting',
    'depends': ['account_reports'],
    'data': [
        'data/customer_vendor_ledger_reports.xml',
        'data/customer_vendor_ledger_actions.xml',
        'data/customer_vendor_ledger_menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'custom_customer_vendor_ledger/static/src/filter_partner_patch.xml',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
