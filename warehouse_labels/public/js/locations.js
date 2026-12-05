(() => {
    "use strict";

    frappe.provide("warehouse_labels");

    const api = "warehouse_labels.api.locations";

    async function call(method, args) {
        const response = await frappe.call({
            method: `${api}.${method}`,
            args,
            type: "POST",
            freeze: true,
        });

        return response.message;
    }

    function escape(value) {
        return frappe.utils.escape_html(
            String(value ?? "")
        );
    }

    warehouse_labels.open_location_generator =
        async function (parent) {

        const defaults = await call(
            "get_defaults",
            { parent_warehouse: parent }
        );

        const presetLabels = {
            shelf: __("Shelf"),
            cabinet: __("Cabinet"),
            drawer: __("Drawer"),
            box: __("Box"),
            container: __("Container"),
            custom: __("Custom pattern"),
        };

        const presetKeys = Object.keys(presetLabels);

        const labelsToKeys = Object.fromEntries(
            presetKeys.map(
                key => [presetLabels[key], key]
            )
        );

        let dialog;
        let updating = false;

        async function updateHierarchy() {
            if (!dialog) return;

            const key = labelsToKeys[
                dialog.get_value("preset")
            ];

            const terminal = (
                key === "box" ||
                key === "container"
            );

            const remaining = defaults.remaining_depth;

            if (terminal || remaining < 2) {
                await dialog.set_value(
                    "hierarchical", 0
                );
            }

            const hierarchical = Boolean(
                dialog.get_value("hierarchical")
            );

            const canGroupSlots = (
                !terminal &&
                remaining >= (hierarchical ? 3 : 2)
            );

            if (!canGroupSlots) {
                await dialog.set_value(
                    "group_slots", 0
                );
            }

            dialog.set_df_property(
                "hierarchical",
                "read_only",
                terminal || remaining < 2 ? 1 : 0
            );

            dialog.set_df_property(
                "group_slots",
                "read_only",
                canGroupSlots ? 0 : 1
            );
        }

        async function updatePreset() {
            if (updating || !dialog) return;

            updating = true;

            try {
                const key = labelsToKeys[
                    dialog.get_value("preset")
                ];

                if (key === "custom") {
                    await updateHierarchy();
                    return;
                }

                const preset = defaults.presets[key];

                if (!preset) return;

                await dialog.set_value(
                    "group_pattern", preset.group
                );

                await dialog.set_value(
                    "leaf_pattern", preset.leaf
                );

                if (
                    key === "box" ||
                    key === "container"
                ) {
                    await dialog.set_value(
                        "hierarchical", 0
                    );

                    await dialog.set_value(
                        "slots", 1
                    );
                }

                await updateHierarchy();

            } finally {
                updating = false;
            }
        }

        dialog = new frappe.ui.Dialog({
            title: __("Generate warehouse locations"),
            size: "large",

            fields: [
                {
                    fieldname: "parent",
                    fieldtype: "Data",
                    label: __("Parent Warehouse"),
                    default: parent,
                    read_only: 1,
                },
                {
                    fieldname: "company",
                    fieldtype: "Data",
                    label: __("Company"),
                    default: defaults.company,
                    read_only: 1,
                },
                {
                    fieldname: "account",
                    fieldtype: "Link",
                    options: "Account",
                    label: __("Stock Account"),
                    default: defaults.account,
                    reqd: 1,
                    get_query() {
                        return {
                            filters: {
                                company: defaults.company,
                                is_group: 0,
                                account_type: "Stock",
                            },
                        };
                    },
                },
                {
                    fieldtype: "Section Break",
                    label: __("Numbering"),
                },
                {
                    fieldname: "preset",
                    fieldtype: "Select",
                    label: __("Numbering preset"),
                    options: presetKeys.map(
                        key => presetLabels[key]
                    ),
                    default: presetLabels.shelf,
                    reqd: 1,
                    onchange: updatePreset,
                },
                {
                    fieldname: "prefix",
                    fieldtype: "Data",
                    label: __("Location prefix"),
                    default: defaults.prefix,
                    reqd: 1,
                },
                {
                    fieldname: "hierarchical",
                    fieldtype: "Check",
                    label: __("Create warehouse groups"),
                    default: defaults.remaining_depth >= 2 ? 1 : 0,
                    onchange: updateHierarchy,
                },
                {
                    fieldname: "group_slots",
                    fieldtype: "Check",
                    label: __("Locations can contain boxes"),
                    default: 0,
                    description: __(
                        "Create locations as groups with a loose-stock location."
                    ),
                },
                {
                    fieldname: "physical_depth",
                    fieldtype: "Data",
                    label: __("Physical warehouse depth"),
                    default: `${defaults.physical_depth} / 4`,
                    read_only: 1,
                },
                {
                    fieldname: "loose_stock_information",
                    fieldtype: "HTML",
                    options: `<p class="text-muted">${
                        escape(__(
                            "Every new group receives a -000 loose-stock location."
                        ))
                    }</p>`,
                },
                {
                    fieldtype: "Column Break",
                },
                {
                    fieldname: "units",
                    fieldtype: "Int",
                    label: __("Number of units"),
                    default: 1,
                    reqd: 1,
                },
                {
                    fieldname: "start_unit",
                    fieldtype: "Int",
                    label: __("First unit number"),
                    default: 1,
                    reqd: 1,
                },
                {
                    fieldname: "slots",
                    fieldtype: "Int",
                    label: __("Locations per unit"),
                    default: 1,
                    reqd: 1,
                },
                {
                    fieldname: "start_slot",
                    fieldtype: "Int",
                    label: __("First location number"),
                    default: 1,
                    reqd: 1,
                },
                {
                    fieldtype: "Section Break",
                    label: __("Numbering patterns"),
                },
                {
                    fieldname: "group_pattern",
                    fieldtype: "Data",
                    label: __("Group pattern"),
                    default: defaults.presets.shelf.group,
                    depends_on: "eval:doc.hierarchical",
                },
                {
                    fieldname: "leaf_pattern",
                    fieldtype: "Data",
                    label: __("Location pattern"),
                    default: defaults.presets.shelf.leaf,
                    reqd: 1,
                    description:
                        "{prefix}, {unit:02d}, " +
                        "{slot:02d}, {index:03d}",
                },
                {
                    fieldtype: "Section Break",
                    label: __("Notes"),
                },
                {
                    fieldname: "notes",
                    fieldtype: "Small Text",
                    label: __("Generator notes"),
                    description: __(
                        "Optional comment saved on the first newly created warehouse."
                    ),
                },
            ],

            primary_action_label: __("Preview"),

            async primary_action(values) {
                const configuration = {
                    ...values,
                    preset: labelsToKeys[values.preset],
                };

                delete configuration.parent;
                delete configuration.company;
                delete configuration.physical_depth;

                const plan = await call(
                    "preview",
                    {
                        parent_warehouse: parent,
                        configuration,
                    }
                );

                showPreview(
                    parent,
                    configuration,
                    plan,
                    dialog
                );
            },
        });

        dialog.show();
        await updateHierarchy();
    };

    function openPrintBatches(names) {
        warehouse_labels.open_dialog(
            "warehouse", names
        );
    }

    function showPreview(
        parent,
        configuration,
        plan,
        editor
    ) {
        const statusLabels = {
            create: __("Create"),
            skip: __("Already exists"),
            conflict: __("Conflict"),
        };

        const rows = plan.rows.map(row => `
            <tr>
                <td>${escape(row.name)}</td>
                <td>${escape(row.parent_warehouse)}</td>
                <td>${escape(
                    row.is_group
                        ? __("Group")
                        : __("Location")
                )}</td>
                <td>${escape(
                    statusLabels[row.status]
                )}</td>
                <td>${escape(
                    row.conflicts.join(", ")
                )}</td>
            </tr>
        `).join("");

        const summary = plan.summary;

        const html = `
            <p>
                ${escape(__("Create"))}:
                <b>${summary.create}</b>
                &nbsp;
                ${escape(__("Already exists"))}:
                <b>${summary.skip}</b>
                &nbsp;
                ${escape(__("Conflict"))}:
                <b>${summary.conflict}</b>
            </p>
            <p>
                ${escape(__("Stock Account"))}:
                ${escape(plan.account)}
            </p>
            ${plan.notes ? `
                <p>
                    <b>${escape(__("Notes"))}:</b>
                    ${escape(plan.notes)}
                </p>
            ` : ""}
            <div style="max-height:420px;overflow:auto">
                <table class="table table-bordered">
                    <thead>
                        <tr>
                            <th>${escape(__("Warehouse"))}</th>
                            <th>${escape(__("Parent"))}</th>
                            <th>${escape(__("Type"))}</th>
                            <th>${escape(__("Status"))}</th>
                            <th>${escape(__("Details"))}</th>
                        </tr>
                    </thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
        `;

        const preview = new frappe.ui.Dialog({
            title: __("Warehouse location preview"),
            size: "extra-large",
            fields: [
                {
                    fieldname: "preview",
                    fieldtype: "HTML",
                },
            ],
            primary_action_label: __("Create locations"),

            async primary_action() {
                if (
                    summary.conflict ||
                    !summary.create
                ) return;

                const button =
                    preview.get_primary_btn();

                button.prop("disabled", true);

                try {
                    const result = await call(
                        "create",
                        {
                            parent_warehouse: parent,
                            configuration,
                            expected_hash: plan.plan_hash,
                        }
                    );

                    preview.hide();

                    frappe.show_alert({
                        message: __(
                            "{0} warehouses created",
                            [result.created.length]
                        ),
                        indicator: "green",
                    });

                    if (
                        window.cur_frm?.doctype ===
                        "Warehouse"
                    ) {
                        cur_frm.reload_doc();
                    }

                    if (
                        window.cur_tree?.doctype ===
                        "Warehouse"
                    ) {
                        cur_tree.make_tree();
                    }

                    if (result.printable.length) {
                        frappe.confirm(
                            __("Print new location labels?"),
                            () => {
                                openPrintBatches(
                                    result.printable
                                );
                            }
                        );
                    }

                } finally {
                    button.prop("disabled", false);
                }
            },

            secondary_action_label: __("Back"),

            secondary_action() {
                preview.hide();
                editor.show();
            },
        });

        preview.fields_dict.preview.$wrapper.html(html);

        editor.hide();
        preview.show();

        if (
            summary.conflict ||
            !summary.create
        ) {
            preview.get_primary_btn().prop(
                "disabled", true
            );
        }
    }

    frappe.ui.form.on("Warehouse", {
        refresh(frm) {
            if (
                frm.is_new() ||
                frm.doc.disabled ||
                !frm.doc.is_group ||
                !frappe.model.can_create("Warehouse")
            ) return;

            frm.add_custom_button(
                __("Generate warehouse locations"),
                () => {
                    warehouse_labels
                        .open_location_generator(
                            frm.doc.name
                        );
                }
            );
        },
    });

})();
