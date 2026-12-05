frappe.ui.form.on("Label Print Job", {
    refresh(frm) {
        const terminal = [
            "Completed",
            "Canceled",
            "Aborted"
        ];

        if (
            frm.is_new()
            || !frappe.user.has_role("System Manager")
            || !frm.doc.cups_job_id
            || terminal.includes(frm.doc.job_state)
        ) {
            return;
        }

        const button = frm.add_custom_button(
            __("Refresh Print Status"),
            async () => {
                button.prop("disabled", true);

                try {
                    const response = await frappe.call({
                        method: "warehouse_labels.api.direct_print.refresh_status",
                        args: {
                            job_name: frm.doc.name
                        },
                        freeze: true,
                        freeze_message: __("Querying print server")
                    });

                    await frm.reload_doc();

                    const result = response.message || {};

                    frappe.show_alert({
                        message: __("Print status") + ": "
                            + __(result.state || "Unknown"),
                        indicator: result.state === "Completed"
                            ? "green"
                            : "orange"
                    });

                } finally {
                    button.prop("disabled", false);
                }
            }
        );
    }
});
