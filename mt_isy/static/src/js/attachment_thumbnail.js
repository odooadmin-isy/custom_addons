import { Attachment } from "@mail/core/common/attachment_model";
import { assignDefined } from "@mail/utils/common/misc";
import { generatePdfThumbnail } from "@mail/utils/common/pdf_thumbnail";
import { patch } from "@web/core/utils/patch";
import { rpc } from "@web/core/network/rpc";
import { url } from "@web/core/utils/urls";

patch(Attachment.prototype, {
    async setPdfThumbnail() {
        const { isPdfValid, thumbnail } = await generatePdfThumbnail(
            url(
                `/mail/attachment/pdf_first_page/${this.id}`,
                assignDefined({}, { access_token: this.ownership_token })
            )
        );
        if (!isPdfValid) {
            return;
        }
        try {
            await rpc(
                "/mail/attachment/update_thumbnail",
                assignDefined(
                    { attachment_id: this.id, thumbnail },
                    { access_token: this.ownership_token }
                )
            );
        } catch {
            // A missing preview must not open an error dialog on the record.
        }
    },
});
