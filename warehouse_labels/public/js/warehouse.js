frappe.ui.form.on("Warehouse", {
    refresh(frm) {
        if (
            frm.is_new() ||
            frm.doc.disabled ||
            frm.doc.is_group
        ) {
            return;
        }

        frm.add_custom_button(
            __("Print label"),
            () => {
                warehouse_labels.open_dialog(
                    "warehouse",
                    [frm.doc.name]
                );
            }
        );
    },
});
