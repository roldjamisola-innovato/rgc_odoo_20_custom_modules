{
    'name': 'PH SLSP Custom Classification',
    'version': '20.0.1.1',
    'summary': 'Adds Goods/Services classification to invoices and SLSP report',
    'description': 'Extends the Philippine Summary List of Sales and Purchases (SLSP) report with a classification column to indicate whether items are Goods, Services, or both.',
    'category': 'Accounting/Localizations',
    'author': 'Harold Jamisola',
    'depends': [
        'account', 
        'l10n_ph_reports'
    ],
    'data': [
        'views/account_move_views.xml',
        'data/account_report_data.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}