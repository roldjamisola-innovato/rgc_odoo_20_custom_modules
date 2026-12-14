{
    'name': 'Custom Payment Adjustments',
    'version': '20.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Extend payment register to handle EWT, Discount, and Bank Fees',
    'author': 'Harold Jamisola',
    'depends': [
        'account',
    ],
    'data': [
        'security/ir.access.csv',
        'views/payment_adjustments_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
