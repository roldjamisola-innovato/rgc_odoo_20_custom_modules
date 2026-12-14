{
    'name': 'Custom Audit Log',
    'version': '20.0.1.0.1',
    'category': 'Tools',
    'summary': 'Track and browse audit logs for CRUD operations',
    'description': """\
Tracks create/write/unlink operations across Odoo models and stores them in a dedicated audit log model.
Includes a UI to browse logs and a JSON endpoint to fetch them.
""",
    'author': 'Custom',
    'depends': ['base', 'web', 'mail', 'hr'],
    'data': [
        'security/audit_log_groups.xml',
        'security/ir.access.csv',
        'security/audit_log_rules.xml',
        'views/audit_log_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'custom_audit_log/static/src/scss/custom_audit_log.scss',
        ],
    },
    'post_init_hook': '_post_init_backfill_departments',
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
