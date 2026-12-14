{
    'name': 'RGC Logo Branding',
    'version': '20.0.1.4.0',
    'summary': 'this is a custom module to replace the default company logo on the login page specifically for RGC',
    'description': """
        This module replaces the default company logo on the login page
        with a static, custom brand logo. It also adds minor styling
        for a cleaner look.
    """,
    'author': 'Innovato Information Technology and Solutions',
    'license': 'LGPL-3',
    'category': 'Theme/Backend',
    'depends': ['web'],
    'data': [
        'views/login_templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'rgc_logo_branding/static/src/css/login.css',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}