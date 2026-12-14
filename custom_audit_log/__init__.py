import logging

from odoo import SUPERUSER_ID, api

from . import models
from . import controllers


_logger = logging.getLogger(__name__)


def _post_init_backfill_departments(env):
	env = env(context={**env.context, 'active_test': False})
	try:
		result = env['custom.audit.log'].sudo().backfill_missing_departments(
			batch_size=1000,
			commit_every_batch=True,
		)
		_logger.info('custom_audit_log post-init department backfill result: %s', result)
	except Exception:
		_logger.exception('custom_audit_log post-init department backfill failed')
