(() => {
    "use strict";

    const settings =
        frappe.treeview_settings["Warehouse"] || {};

    if (settings._warehouse_labels_registered) {
        return;
    }

    // Preserve native tree actions.
    settings.extend_toolbar = true;

    settings.toolbar = [
        ...(settings.toolbar || []),
        {
            label: __("Print label"),
            icon: "printer",

            condition(node) {
                return (
                    !node.is_root &&
                    !node.expandable &&
                    frappe.model.can_read("Warehouse")
                );
            },

            async click(node) {
                try {
                    const result = await frappe.call({
                        method: "frappe.client.get",
                        type: "GET",
                        args: {
                            doctype: "Warehouse",
                            name: node.label,
                        },
                    });

                    const doc = result.message;

                    if (
                        !doc ||
                        doc.disabled ||
                        doc.is_group
                    ) {
                        frappe.msgprint(
                            __(
                                "Select an enabled leaf warehouse"
                            )
                        );
                        return;
                    }

                    await warehouse_labels.open_dialog(
                        "warehouse",
                        [doc.name]
                    );
                } catch (error) {
                    console.error(
                        "Warehouse label action failed",
                        error
                    );
                }
            },
        },
    ];

    settings._warehouse_labels_registered = true;

    frappe.treeview_settings["Warehouse"] = settings;
})();


// WAREHOUSE LOCATION GENERATOR
(() => {
    const settings =
        frappe.treeview_settings["Warehouse"];

    settings.extend_toolbar = true;

    settings.toolbar = [
        ...(settings.toolbar || []),
        {
            label: __("Generate warehouse locations"),
            icon: "plus",

            condition(node) {
                return (
                    !node.is_root &&
                    node.expandable &&
                    frappe.model.can_create("Warehouse")
                );
            },

            click(node) {
                warehouse_labels.open_location_generator(
                    node.label
                );
            },
        },
    ];
})();
