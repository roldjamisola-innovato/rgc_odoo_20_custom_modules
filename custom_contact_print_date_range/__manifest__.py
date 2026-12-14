{
    'name': 'Custom SOA Date Filter Wizard',
    'version': '20.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Filter SOA Reports by Date Range',
    'author': 'Harold Jamisola',
    'depends': ['base', 'account'],
    'data': [
        'security/ir.access.csv',
        'views/soa_wizard_view.xml',
        'views/partner_view.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}