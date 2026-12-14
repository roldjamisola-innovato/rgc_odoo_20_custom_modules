# -*- coding: utf-8 -*-
{
    'name': 'Custom General Ledger',
    'version': '20.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Adds Sales Invoice No. column to the General Ledger report',
    'depends': ['account_reports'],
    'license': 'LGPL-3',
    'data': [
        'data/general_ledger_columns.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'custom_general_ledger/static/src/js/search_bar_patch.js',
        ],
    },
    'installable': True,
    'auto_install': False,
    'post_init_hook': '_post_init_hook',
}
