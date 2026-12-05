frappe.provide("warehouse_labels");

(() => {
    "use strict";

    const api = "warehouse_labels.api.printing";

    const optionFields = [
        "width_mm",
        "height_mm",
        "symbology",
        "show_title",
        "show_description",
        "show_code",
        "title_font_pt",
        "description_font_pt",
        "code_font_pt",
        "arrow_direction",
        "arrow_position",
        "arrow_size_mm",
    ];

    const directions = [
        "None",
        "Up", "Up Right", "Right",
        "Down Right", "Down",
        "Down Left", "Left", "Up Left",
    ];

    const escape = value =>
        frappe.utils.escape_html(
            String(value ?? "")
        );

    async function call(method, args, type = "POST") {
        const response = await frappe.call({
            method: `${api}.${method}`,
            args,
            type,
        });

        return response.message;
    }

    async function download(args) {
        const response = await fetch(
            `/api/method/${api}.generate`,
            {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "X-Frappe-CSRF-Token":
                        frappe.csrf_token,
                },
                body: JSON.stringify(args),
            }
        );

        const type = (
            response.headers.get("content-type") || ""
        );

        if (
            !response.ok ||
            type.includes("application/json") ||
            type.includes("text/html")
        ) {
            let message = __("Label generation failed");

            try {
                const data = await response.json();

                if (data._server_messages) {
                    const messages = JSON.parse(
                        data._server_messages
                    );

                    const first = JSON.parse(
                        messages[0]
                    );

                    message = first.message || message;
                } else {
                    message = data.message || message;
                }
            } catch (_) {
                // Keep generic error message.
            }

            throw new Error(String(message));
        }

        const blob = await response.blob();

        let extension = args.output_format.toLowerCase();

        if (type.includes("application/zip")) {
            extension = "zip";
        }

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");

        link.href = url;
        link.download = `${args.kind}-labels.${extension}`;

        document.body.appendChild(link);
        link.click();
        link.remove();

        setTimeout(
            () => URL.revokeObjectURL(url),
            30000
        );
    }

    function selectField(name, label, options, value) {
        return {
            fieldname: name,
            fieldtype: "Select",
            label: __(label),
            options,
            default: value,
            reqd: 1,
        };
    }

    function numberField(name, label, value) {
        return {
            fieldname: name,
            fieldtype: "Float",
            label: __(label),
            default: value,
            reqd: 1,
        };
    }

    function checkField(name, label, value) {
        return {
            fieldname: name,
            fieldtype: "Check",
            label: __(label),
            default: value,
        };
    }

    warehouse_labels.open_profile_dialog = async (
        kind, names
    ) => {
        names = [...new Set(names || [])];

        if (!names.length || names.length > 500) {
            frappe.msgprint(
                __("Select between 1 and 500 labels")
            );
            return;
        }

        const defaults = await call(
            "get_defaults",
            {kind},
            "GET"
        );

        const profiles = new Map(
            defaults.profiles.map(
                row => [row.name, row]
            )
        );

        const layouts = new Map(
            defaults.layouts.map(
                row => [row.name, row]
            )
        );

        if (!profiles.size || !layouts.size) {
            frappe.msgprint(
                __("Configure printer profiles and layouts first")
            );
            return;
        }

        const initialLayout = (
            layouts.get(defaults.default_layout) ||
            defaults.layouts[0]
        );

        const initialProfile = (
            profiles.get(initialLayout.printer_profile) ||
            profiles.get(defaults.default_profile) ||
            defaults.profiles[0]
        );

        let barcodes = [];

        if (kind === "item" && names.length === 1) {
            const response = await frappe.call({
                method: "warehouse_labels.api.labels.get_barcodes",
                args: {item: names[0]},
                type: "GET",
            });

            const data = response.message;

            barcodes = Array.isArray(data)
                ? data
                : (data?.barcodes || []);

            barcodes = barcodes.map(
                row => typeof row === "string"
                    ? row
                    : row.barcode
            ).filter(Boolean);
        }

        let dialog;
        let busy = false;
        let updating = true;
        let revision = 0;

        const fields = [
            {
                fieldname: "record_count",
                fieldtype: "Int",
                label: __("Selected labels"),
                default: names.length,
                read_only: 1,
            },
            selectField(
                "profile_name",
                "Printer Profile",
                [...profiles.keys()],
                initialProfile.name
            ),
            selectField(
                "layout_name",
                "Label Layout",
                [...layouts.keys()],
                initialLayout.name
            ),
            {
                fieldname: "profile_information",
                fieldtype: "HTML",
            },
            {
                fieldtype: "Section Break",
                label: __("Label dimensions"),
            },
            numberField(
                "width_mm",
                "Label Width (mm)",
                initialLayout.width_mm
            ),
            {
                fieldtype: "Column Break",
            },
            numberField(
                "height_mm",
                "Label Height (mm)",
                initialLayout.height_mm
            ),
            {
                fieldtype: "Section Break",
                label: __("Label Content"),
            },
            selectField(
                "symbology",
                "Barcode Type",
                ["Code128", "QR", "None"],
                initialLayout.symbology
            ),
            checkField(
                "show_title",
                "Show Title",
                initialLayout.show_title
            ),
            checkField(
                "show_description",
                "Show Description",
                initialLayout.show_description
            ),
            checkField(
                "show_code",
                "Show Barcode Text",
                initialLayout.show_code
            ),
            {
                fieldtype: "Column Break",
            },
            numberField(
                "title_font_pt",
                "Title Font Size (pt)",
                initialLayout.title_font_pt
            ),
            numberField(
                "description_font_pt",
                "Description Font Size (pt)",
                initialLayout.description_font_pt
            ),
            numberField(
                "code_font_pt",
                "Code Font Size (pt)",
                initialLayout.code_font_pt
            ),
        ];

        if (barcodes.length) {
            fields.push(
                selectField(
                    "barcode",
                    "Barcode",
                    barcodes,
                    barcodes.includes(names[0])
                        ? names[0]
                        : barcodes[0]
                )
            );
        }

        fields.push(
            {
                fieldtype: "Section Break",
                label: __("Direction Arrow"),
            },
            selectField(
                "arrow_direction",
                "Arrow Direction",
                directions,
                initialLayout.arrow_direction
            ),
            selectField(
                "arrow_position",
                "Arrow Position",
                ["Left", "Right"],
                initialLayout.arrow_position
            ),
            numberField(
                "arrow_size_mm",
                "Arrow Size (mm)",
                initialLayout.arrow_size_mm
            ),
            {
                fieldname: "individual_arrows",
                fieldtype: "Check",
                label: __("Individual arrows"),
                default: 0,
            },
            {
                fieldname: "arrow_rows",
                fieldtype: "Table",
                label: __("Individual arrow directions"),
                depends_on: "eval:doc.individual_arrows",
                cannot_add_rows: true,
                cannot_delete_rows: true,
                in_place_edit: true,
                data: names.map(name => ({
                    name,
                    document_name: name,
                    direction: "Shared",
                })),
                fields: [
                    {
                        fieldname: "document_name",
                        fieldtype: "Data",
                        label: __("Document"),
                        in_list_view: 1,
                        read_only: 1,
                        columns: 6,
                    },
                    {
                        fieldname: "direction",
                        fieldtype: "Select",
                        label: __("Arrow Direction"),
                        options: [
                            "Shared", ...directions
                        ],
                        default: "Shared",
                        in_list_view: 1,
                        columns: 4,
                    },
                ],
            },
            {
                fieldtype: "Section Break",
                label: __("Print output"),
            },
            selectField(
                "output_format",
                "Output Format",
                ["PDF", "PNG", "ZPL"],
                initialProfile.output_format
            ),
            selectField(
                "paper",
                "Paper",
                ["roll", "A4"],
                initialProfile.medium === "Sheet"
                    ? "A4"
                    : "roll"
            ),
            {
                fieldname: "copies",
                fieldtype: "Int",
                label: __("Copies"),
                default: 1,
                reqd: 1,
            },
            {
                fieldtype: "Section Break",
                label: __("Preview"),
            },
            selectField(
                "preview_name",
                "Preview label",
                names,
                names[0]
            ),
            {
                fieldname: "refresh_preview",
                fieldtype: "Button",
                label: __("Refresh preview"),
                click: () => refreshPreview(),
            },
            {
                fieldname: "preview_image",
                fieldtype: "HTML",
            },
            {
                fieldname: "notes",
                fieldtype: "Small Text",
                label: __("Notes"),
                description: __(
                    "Notes are stored with direct print jobs."
                ),
            }
        );

        function request(values) {
            const arrows = new Map();

            if (values.individual_arrows) {
                for (const row of values.arrow_rows || []) {
                    arrows.set(
                        row.document_name,
                        row.direction
                    );
                }
            }

            const selections = names.map(name => {
                const result = {name};

                if (arrows.has(name)) {
                    result.arrow_direction =
                        arrows.get(name);
                }

                if (
                    kind === "item" &&
                    names.length === 1 &&
                    values.barcode
                ) {
                    result.barcode = values.barcode;
                }

                return result;
            });

            const overrides = {};

            for (const field of optionFields) {
                overrides[field] = values[field];
            }

            return {
                kind,
                selections,
                profile_name: values.profile_name,
                layout_name: values.layout_name,
                overrides,
            };
        }

        function invalidatePreview() {
            revision++;

            dialog.fields_dict.preview_image
                .$wrapper.html(
                    `<p class="text-muted">${
                        escape(__("Refresh preview"))
                    }</p>`
                );
        }

        async function refreshPreview() {
            if (updating) return;

            const values = dialog.get_values(true);

            if (!values) return;

            const current = ++revision;

            const args = request(values);

            args.selections = args.selections.filter(
                row => row.name === values.preview_name
            );

            const wrapper = (
                dialog.fields_dict.preview_image.$wrapper
            );

            wrapper.text(__("Generating preview"));

            try {
                const result = await call(
                    "preview", args
                );

                if (current !== revision) return;

                if (!/^[A-Za-z0-9+/=]+$/.test(
                    result.image
                )) {
                    throw new Error(
                        __("Invalid preview image")
                    );
                }

                wrapper.html(`
                    <div style="
                        padding:12px;
                        background:#e5e7eb;
                        text-align:center;
                    ">
                        <img
                            src="data:image/png;base64,${result.image}"
                            style="
                                max-width:100%;
                                max-height:420px;
                                border:1px solid #999;
                                image-rendering:pixelated;
                                background:white;
                            "
                        >
                    </div>
                    <p class="text-muted mt-2">
                        ${escape(result.width_mm)} ×
                        ${escape(result.height_mm)} mm ·
                        ${escape(result.dpi)} dpi ·
                        ${escape(result.geometry.width_px)} ×
                        ${escape(result.geometry.height_px)} px
                    </p>
                `);

            } catch (error) {
                if (current !== revision) return;

                const message = (
                    values.symbology === "QR"
                    ? __("QR preview failed. If space is insufficient, disable barcode text or use a larger label.")
                    : __("Preview could not be generated")
                );

                wrapper.text(message);
            }
        }

        async function updateProfile() {
            const profile = profiles.get(
                dialog.get_value("profile_name")
            );

            if (!profile) return;

            await dialog.set_value(
                "output_format",
                profile.output_format
            );

            await dialog.set_value(
                "paper",
                profile.medium === "Sheet"
                    ? "A4"
                    : "roll"
            );

            dialog.fields_dict.profile_information
                .$wrapper.html(`
                    <p class="text-muted">
                        ${escape(profile.printer_model)}
                        · ${escape(profile.dpi)} dpi
                        · ${escape(profile.max_width_mm)}
                        × ${escape(profile.max_height_mm)} mm
                        ${profile.cups_queue
                            ? `<br>CUPS: ${
                                escape(profile.cups_queue)
                            }`
                            : ""}
                    </p>
                `);

            invalidatePreview();
        }

        async function updateLayout() {
            if (updating) return;

            const layout = layouts.get(
                dialog.get_value("layout_name")
            );

            if (!layout) return;

            updating = true;

            try {
                for (const field of optionFields) {
                    await dialog.set_value(
                        field, layout[field]
                    );
                }

                if (profiles.has(
                    layout.printer_profile
                )) {
                    await dialog.set_value(
                        "profile_name",
                        layout.printer_profile
                    );
                }

                await updateProfile();

            } finally {
                updating = false;
            }
        }

        dialog = new frappe.ui.Dialog({
            title: __("Print labels"),
            size: "large",
            fields,
            primary_action_label: __("Download labels"),

            async primary_action(values) {
                if (busy) return;

                const copies = Number(values.copies);

                if (
                    !Number.isInteger(copies) ||
                    copies < 1 ||
                    copies * names.length > 500
                ) {
                    frappe.msgprint(
                        __("Too many labels")
                    );
                    return;
                }

                busy = true;

                dialog.get_primary_btn()
                    .prop("disabled", true);

                frappe.dom.freeze(
                    __("Generating labels")
                );

                try {
                    await download({
                        ...request(values),
                        copies,
                        output_format: values.output_format,
                        paper: values.paper,
                    });

                    frappe.show_alert({
                        message: __("Labels generated"),
                        indicator: "green",
                    });

                } catch (error) {
                    frappe.msgprint(
                        escape(error.message)
                    );

                } finally {
                    busy = false;

                    frappe.dom.unfreeze();

                    dialog.get_primary_btn()
                        .prop("disabled", false);
                }
            },
        });

        dialog.fields_dict.profile_name.df.onchange =
            async () => {
                if (!updating) await updateProfile();
            };

        dialog.fields_dict.layout_name.df.onchange =
            updateLayout;

        for (const field of [
            ...optionFields,
            "individual_arrows",
            "preview_name",
            "barcode",
        ]) {
            if (dialog.fields_dict[field]) {
                dialog.fields_dict[field].df.onchange =
                    () => {
                        if (!updating) {
                            invalidatePreview();
                        }
                    };
            }
        }


        let pendingRequest = null;
        if (
            frappe.user.has_role("System Manager") ||
            frappe.session.user === "Administrator"
        ) {
            dialog.set_secondary_action_label(
                __("Direct print")
            );

            dialog.set_secondary_action(() => {
                if (busy || updating) return;

                const values = dialog.get_values();

                if (!values) return;

                const copies = Number(values.copies);

                if (
                    !Number.isInteger(copies) ||
                    copies < 1 ||
                    copies * names.length > 500
                ) {
                    frappe.msgprint(__("Too many labels"));
                    return;
                }

                const payload = {...request(values), copies, notes: values.notes || ""};
                const signature = JSON.stringify(payload);
                if (pendingRequest && pendingRequest.signature !== signature) {
                    frappe.msgprint(__("Previous print outcome unresolved. Check print history before starting a new print."));
                    return;
                }
                // Lock before opening confirmation.
                busy = true;

                const button = dialog.get_secondary_btn();

                button.prop("disabled", true);
                dialog.get_primary_btn()
                    .prop("disabled", true);

                const unlock = () => {
                    busy = false;
                    button.prop("disabled", false);
                    dialog.get_primary_btn()
                        .prop("disabled", false);
                };

                frappe.confirm(
                    __("Submit physical print job?"),

                    async () => {
                        try {
                            if (!pendingRequest) {
                                const bytes = crypto.getRandomValues(new Uint8Array(16));
                                bytes[6] = (bytes[6] & 15) | 64;
                                bytes[8] = (bytes[8] & 63) | 128;
                                const hex = Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("");
                                pendingRequest = {signature, id: hex.replace(/^(........)(....)(....)(....)(............)$/, "$1-$2-$3-$4-$5")};
                            }
                            const response = await frappe.call({
                                method:
                                    "warehouse_labels.api.direct_print.submit",
                                args: {
                                    ...payload,
                                    request_id: pendingRequest.id
                                },
                                freeze: true
                            });

                            const job = response.message || {};
                            if (job.job && !["Unknown", "Submitting"].includes(job.state)) pendingRequest = null;

                            const message =
                                $("<div>");

                            $("<p>")
                                .text(
                                    __(job.state || "Unknown")
                                    + ": "
                                    + (job.cups_job_id || job.job || "")
                                )
                                .appendTo(message);

                            if (["Unknown", "Submitting"].includes(job.state)) {
                                $("<p>")
                                    .text(__(
                                        "Do not retry an unknown print job automatically."
                                    ))
                                    .appendTo(message);
                            }

                            if (job.job) {
                                $("<a>")
                                    .attr(
                                        "href",
                                        "/desk/label-print-job/"
                                        + encodeURIComponent(job.job)
                                    )
                                    .text(__("Open Print Job"))
                                    .appendTo(message);
                            }

                            frappe.msgprint({
                                title: __("Print Job"),
                                message: message.html(),
                                indicator:
                                    job.state === "Accepted"
                                    ? "green"
                                    : "orange"
                            });

                        } finally {
                            unlock();
                        }
                    },

                    unlock
                );
            });
        }

        // Explicitly initialize every control before
        // opening the dialog or validating required fields.
        try {
            for (const field of fields) {
                if (
                    field.fieldname &&
                    field.default !== undefined &&
                    dialog.fields_dict[field.fieldname]
                ) {
                    await dialog.set_value(
                        field.fieldname,
                        field.default
                    );
                }
            }

            await updateProfile();

        } finally {
            updating = false;
        }

        dialog.show();
        await refreshPreview();
    };

    // Existing Item and Warehouse actions use the
    // new dialog without changing their integration.
    warehouse_labels.open_legacy_dialog =
        warehouse_labels.open_dialog;

    warehouse_labels.open_dialog =
        warehouse_labels.open_profile_dialog;
})();
