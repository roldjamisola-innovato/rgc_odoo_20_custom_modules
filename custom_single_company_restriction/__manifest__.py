{
    'name': 'Single Company View Restriction',
    'version': '20.0.1.0.0',
    'summary': 'Restrict non-admin users to selecting only one company at a time',
    'description': """
        This module adds a per-user setting "Single Company Restriction".
        When enabled, the user can only have one company active at a time in the
        company switcher. This prevents cross-company encoding errors and keeps
        multi-company bank accounts from cluttering the screen.

        Administrators are never affected by this restriction.
    """,
    'author': 'Custom',
    'category': 'Technical',
    'depends': ['base', 'web'],
    'data': [
        'security/ir.access.csv',
        'views/res_users_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'custom_single_company_restriction/static/src/single_company_restriction.js',
            'custom_single_company_restriction/static/src/single_company_restriction.xml',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
