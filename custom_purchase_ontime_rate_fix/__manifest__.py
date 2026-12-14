# -*- coding: utf-8 -*-
{
    'name': 'Custom Purchase On-Time Rate Fix',
    'version': '20.0.1.0',
    'category': 'Purchases',
    'summary': 'Fixes a crash in the vendor On-Time Delivery Rate compute when a purchase order line has no scheduled date',
    'description': """
        Odoo's standard `res.partner._compute_on_time_rate` (from purchase_stock)
        assumes every purchase order line linked to a done stock move has a
        scheduled date (`date_planned`) set. Since that field is user-editable,
        it can end up blank, which crashes the compute with:
        AttributeError: 'bool' object has no attribute 'date'

        This module overrides the compute to skip moves whose purchase order
        line has no scheduled date instead of crashing.
    """,
    'author': 'RGC',
    'license': 'LGPL-3',
    'depends': ['purchase_stock'],
    'installable': True,
    'application': False,
    'auto_install': False,
}
