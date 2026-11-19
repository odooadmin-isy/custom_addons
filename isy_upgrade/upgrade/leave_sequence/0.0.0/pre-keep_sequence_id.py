# -*- coding: utf-8 -*-
"""Keep v17 sequence_id on hr.leave while the paid v19 module still loads."""


def migrate(cr, version):
    from odoo import fields
    from odoo.addons.leave_sequence.models.hr_leave import HolidaysRequest

    HolidaysRequest.sequence_id = fields.Char(string='Sequence', readonly=True, copy=False)
