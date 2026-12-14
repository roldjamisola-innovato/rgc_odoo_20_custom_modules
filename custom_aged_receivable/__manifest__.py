# -*- coding: utf-8 -*-
{
    'name': 'Custom Aged Receivable Report',
    'version': '20.0.1.1',
    'category': 'Accounting',
    'summary': 'Custom Aged Receivable with Doc Code, Payment Terms, Sales Invoice Number and Customer Tags',
    'description': """
        This module extends the standard Aged Receivable report to include:
        - Payment Terms
        - Sales Invoice Number (x_studio_sales_invoice_no)
        - Customer Tags
        - Partner Name
        
        The Doc Code field uses the company's shortname field which can be configured
        in the company settings. If not set, it falls back to the legacy logic based
        on company name pattern matching.
        
        Note: For Odoo 18, this module provides the data structure.
        Report customization requires account_reports enterprise module.
    """,
    'author': 'Ariel V. Recto',
    'license': 'LGPL-3',
    'depends': ['account_reports', 'sale', 'base'],
    'data': [
        'views/aged_receivable_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
