frappe.listview_settings["Label Print Job"] = {
    add_fields: [
        "cups_job_id",
        "job_state",
        "printer_profile",
        "label_count",
        "last_status_check"
    ],

    hide_name_column: true,
    has_indicator_for_draft: true,

    get_indicator(doc) {
        const colors = {
            Submitting: "blue",
            Accepted: "blue",
            Pending: "orange",
            Held: "orange",
            Processing: "blue",
            Stopped: "red",
            Unknown: "orange",
            Completed: "green",
            Canceled: "gray",
            Aborted: "red"
        };

        const state = doc.job_state || "Unknown";

        return [
            __(state),
            colors[state] || "gray",
            "job_state,=," + state
        ];
    },

    onload(listview) {
        listview.page.add_inner_button(
            __("Refresh Print Status"),
            async () => {
                await frappe.call({
                    method:
                        "warehouse_labels.api.job_monitor.refresh_now",
                    freeze: true
                });

                await listview.refresh();
            }
        );

        if (warehouse_labels.job_list_timer) {
            clearInterval(
                warehouse_labels.job_list_timer
            );
        }

        let refreshing = false;

        warehouse_labels.job_list_timer =
            setInterval(async () => {
                const route = frappe.get_route();

                if (
                    route[0] !== "List" ||
                    route[1] !== "Label Print Job"
                ) {
                    clearInterval(
                        warehouse_labels.job_list_timer
                    );

                    warehouse_labels.job_list_timer = null;
                    return;
                }

                if (document.hidden || refreshing) {
                    return;
                }

                refreshing = true;

                try {
                    await listview.refresh();
                } finally {
                    refreshing = false;
                }
            }, 15000);
    }
};
