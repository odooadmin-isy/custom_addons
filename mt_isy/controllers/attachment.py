# -*- coding: utf-8 -*-
import base64

from odoo import http
from odoo.exceptions import UserError
from odoo.http import request
from odoo.addons.mail.controllers.attachment import AttachmentController
from odoo.addons.mail.tools.discuss import Store, add_guest_to_context
from odoo.tools.misc import file_open


class IsyAttachmentController(AttachmentController):
    @http.route(
        "/mail/attachment/update_thumbnail",
        auth="public",
        methods=["POST"],
        type="jsonrpc",
    )
    @add_guest_to_context
    def mail_attachement_update_thumbnail(self, attachment_id, thumbnail=None, access_token=None):
        """Save a PDF preview for an attachment the user can already read.

        The invoice form generates that preview locally. The standard route
        requires write access, so a sent invoice PDF (readable, not writable)
        answers 404 and the form opens an error dialog.
        """
        attachment = request.env["ir.attachment"].browse(int(attachment_id)).exists()
        if not attachment or not (
            attachment.has_access("write")
            or attachment.has_access("read")
            or attachment._has_attachments_ownership([access_token])
        ):
            raise request.not_found()
        attachment_sudo = attachment.sudo()
        if attachment_sudo.mimetype != "application/pdf":
            raise UserError(request.env._("Only PDF files can have thumbnail."))
        if not thumbnail:
            with file_open("web/static/img/mimetypes/unknown.svg") as unknown_svg:
                thumbnail = base64.b64encode(unknown_svg.read().encode())
        attachment_sudo.thumbnail = thumbnail
        Store(bus_channel=attachment_sudo).add(attachment_sudo, ["has_thumbnail"]).bus_send()
