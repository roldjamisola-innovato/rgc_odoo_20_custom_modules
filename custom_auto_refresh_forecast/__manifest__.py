{
    'name': 'Auto Refresh Sales & Purchase Orders Forecast',
    'version': '20.0.1.0.0',
    'category': 'Customizations',
    'summary': 'Ensures fresh stock forecast values when opening SO and PO forms.',
    'description': """
        Invalidates stock forecast cache on sale.order and purchase.order lines 
        whenever a record is loaded/read.
    """,
    'author': 'Harold Jamisola',
    'depends': ['sale_management', 'purchase', 'web'],
    'assets': {
        'web.assets_backend': [
            'custom_auto_refresh_forecast/static/src/js/form_controller_patch.js',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}