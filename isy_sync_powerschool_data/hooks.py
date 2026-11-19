# -*- coding: utf-8 -*-

import logging

_logger = logging.getLogger(__name__)


def pre_init_hook(env):
    env.cr.execute(
        """
        ALTER TABLE res_partner
        ADD COLUMN IF NOT EXISTS x_studio_is_a_employee_1 boolean
        """
    )
    _logger.info("isy_sync_powerschool_data: ensured res_partner.x_studio_is_a_employee_1 exists")
