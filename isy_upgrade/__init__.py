# -*- coding: utf-8 -*-

from .hooks import prepare_restored_database


def post_init_hook(env):
    prepare_restored_database(env.cr)
