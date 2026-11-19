import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { FormController } from "@web/views/form/form_controller";

patch(FormController.prototype, {
    /**
     * Ask whether to save dirty changes before leaving the form.
     * @returns {Promise<boolean|null>} true to save, false to discard, null to stay
     */
    _confirmUnsavedChanges() {
        return new Promise((resolve) => {
            this.dialogService.add(ConfirmationDialog, {
                title: _t("Unsaved changes"),
                body: _t("Do you want to save changes before leaving?"),
                confirmLabel: _t("Save"),
                cancelLabel: _t("Discard"),
                confirm: () => resolve(true),
                cancel: () => resolve(false),
                dismiss: () => resolve(null),
            });
        });
    },

    /**
     * @override Prevent autosave on leave; prompt instead.
     * Unsaved new records are dropped silently when going back.
     */
    async beforeLeave({ forceLeave } = {}) {
        try {
            if (forceLeave || !this.model?.root || this.model.root.isNew) {
                return;
            }
            const dirty = await this.model.root.isDirty();
            if (!dirty) {
                return;
            }
            const choice = await this._confirmUnsavedChanges();
            if (choice === null) {
                return false;
            }
            if (choice) {
                return this.save({
                    reload: false,
                    onError: (error, options) => this.onSaveError(error, options, true),
                });
            }
            await this.model.root.discard();
        } catch (error) {
            console.error("save_edit_auto_restrict beforeLeave failed", error);
        }
    },

    /**
     * @override Do not urgent-save on tab close; warn the browser instead.
     */
    beforeUnload(ev) {
        if (this.model.root.dirty) {
            ev.preventDefault();
            ev.returnValue = _t("Unsaved changes");
        }
    },

    /**
     * @override Do not autosave when the browser tab is hidden.
     */
    beforeVisibilityChange() {},
});
