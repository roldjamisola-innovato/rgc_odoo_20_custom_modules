# -*- coding: utf-8 -*-
{
    'name': "Custom BIR Sales Invoice Report",
    'summary': """
        Formats the invoice report to print on pre-printed, BIR-compliant sales invoice forms.
    """,
    'author': "Innovato Information Technology Solutions",
    'license': 'LGPL-3',
    'website': "https://www.innovatotec.com",
    'category': 'Accounting/Reporting',
    'version': '20.0.1.0.0', # Incremented version
    'depends': ['account'],
    'data': [
        'models/res_partner_fields.xml', # <-- ADD THIS LINE
        'report/report_actions.xml',
        'report/report_invoice_template_a.xml',
        'report/report_invoice_template_b.xml',
        'report/report_invoice_template_c.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}