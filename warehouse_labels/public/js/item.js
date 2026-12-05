frappe.ui.form.on("Item", {
    refresh(frm) {
        if (
            frm.is_new() ||
            frm.doc.disabled ||
            frm.doc.has_variants
        ) {
            return;
        }

        frm.add_custom_button(
            __("Print label"),
            () => {
                warehouse_labels.open_dialog(
                    "item",
                    [frm.doc.name]
                );
            }
        );
    },
});
