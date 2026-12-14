{
    'name': 'Custom Data Cleanup',
    'version': '20.0.1.0.0',
    'summary': 'Safely remove accounting and stock move history in databases',
    'category': 'Tools',
    'author': 'Harold Delima Jamisola',
    'depends': ['base', 'account', 'stock', 'sale_management', 'purchase'],
    'data': [
        'security/ir.access.csv',
        'wizard/cleanup_wizard_views.xml',
    ],
    'application': True,
    'installable': True,
    'license': 'LGPL-3',
}