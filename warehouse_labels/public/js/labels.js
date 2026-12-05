frappe.provide("warehouse_labels");

(() => {
    "use strict";

    const api = "warehouse_labels.api.labels";

    async function download(payload) {
        const response = await fetch(
            `/api/method/${api}.generate`,
            {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "X-Frappe-CSRF-Token": frappe.csrf_token,
                    "Accept": "*/*",
                },
                body: JSON.stringify(payload),
            }
        );

        const contentType =
            response.headers.get("content-type") || "";

        if (
            !response.ok ||
            contentType.includes("application/json") ||
            contentType.includes("text/html")
        ) {
            let message = __("Label generation failed");

            try {
                const result = await response.json();

                if (result._server_messages) {
                    const messages = JSON.parse(
                        result._server_messages
                    );

                    const parsed = JSON.parse(messages[0]);

                    if (parsed.message) {
                        message = parsed.message;
                    }
                }
            } catch (_) {
                // Keep generic error message.
            }

            throw new Error(message);
        }

        const blob = await response.blob();

        if (!blob.size) {
            throw new Error(__("Empty download"));
        }

        const options = payload.options;

        const filename =
            `${payload.kind}-labels-` +
            `${options.width}x${options.height}-` +
            `${options.dpi}dpi.${payload.output_format}`;

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");

        try {
            link.href = url;
            link.download = filename;

            document.body.appendChild(link);
            link.click();
        } finally {
            link.remove();

            setTimeout(() => {
                URL.revokeObjectURL(url);
            }, 30000);
        }
    }

    warehouse_labels.open_dialog = async function (
        kind,
        names
    ) {
        names = [...new Set(names || [])];

        if (!names.length) {
            frappe.msgprint(
                __("Select at least one record")
            );
            return;
        }

        if (names.length > 100) {
            frappe.msgprint(
                __("Select no more than 100 records")
            );
            return;
        }

        const isItem = kind === "item";
        let barcodes = [];

        if (isItem && names.length === 1) {
            try {
                const result = await frappe.call({
                    method: `${api}.get_barcodes`,
                    type: "GET",
                    args: {
                        item: names[0],
                    },
                });

                barcodes = result.message || [];

                if (!barcodes.length) {
                    frappe.msgprint(
                        __("No registered barcode")
                    );
                    return;
                }
            } catch (_) {
                return;
            }
        }

        const fields = [
            {
                fieldname: "record_count",
                fieldtype: "Int",
                label: __("Selected records"),
                default: names.length,
                read_only: 1,
            },
            {
                fieldname: "size_section",
                fieldtype: "Section Break",
                label: __("Label dimensions"),
            },
            {
                fieldname: "width",
                fieldtype: "Int",
                label: __("Width (mm)"),
                default: isItem ? 50 : 70,
                reqd: 1,
            },
            {
                fieldname: "size_column",
                fieldtype: "Column Break",
            },
            {
                fieldname: "height",
                fieldtype: "Int",
                label: __("Height (mm)"),
                default: isItem ? 25 : 35,
                reqd: 1,
            },
            {
                fieldname: "barcode_section",
                fieldtype: "Section Break",
                label: __("Barcode"),
            },
            {
                fieldname: "symbology",
                fieldtype: "Select",
                label: __("Barcode type"),
                options: ["Code128", "QR"],
                default: "Code128",
                reqd: 1,
            },
            {
                fieldname: "barcode_column",
                fieldtype: "Column Break",
            },
            {
                fieldname: "dpi",
                fieldtype: "Select",
                label: __("Resolution (dpi)"),
                options: ["203", "300"],
                default: "300",
                reqd: 1,
            },
        ];

        if (barcodes.length) {
            fields.push({
                fieldname: "barcode_section_2",
                fieldtype: "Section Break",
            });

            fields.push({
                fieldname: "barcode",
                fieldtype: "Select",
                label: __("Registered barcode"),
                options: barcodes,
                default: barcodes.includes(names[0])
                    ? names[0]
                    : barcodes[0],
                reqd: 1,
            });
        }

        fields.push(
            {
                fieldname: "output_section",
                fieldtype: "Section Break",
                label: __("Output"),
            },
            {
                fieldname: "output_format",
                fieldtype: "Select",
                label: __("Output format"),
                options: ["PDF", "ZPL"],
                default: "PDF",
                reqd: 1,
            },
            {
                fieldname: "paper",
                fieldtype: "Select",
                label: __("Paper format"),
                options: ["Roll", "A4"],
                default: "Roll",
                depends_on:
                    'eval:doc.output_format=="PDF"',
            },
            {
                fieldname: "output_column",
                fieldtype: "Column Break",
            },
            {
                fieldname: "copies",
                fieldtype: "Int",
                label: __("Copies per record"),
                default: 1,
                reqd: 1,
            }
        );

        let busy = false;

        const dialog = new frappe.ui.Dialog({
            title: isItem
                ? __("Print item labels")
                : __("Print warehouse labels"),

            fields: fields,

            primary_action_label: __("Download labels"),

            async primary_action(values) {
                if (busy) {
                    return;
                }

                const options = {
                    width: Number(values.width),
                    height: Number(values.height),
                    copies: Number(values.copies),
                    dpi: Number(values.dpi),
                    symbology:
                        values.symbology.toLowerCase(),
                    paper:
                        values.output_format === "ZPL"
                            ? "roll"
                            : values.paper === "A4"
                                ? "A4"
                                : "roll",
                };

                if (
                    !Number.isInteger(options.width) ||
                    options.width < 30 ||
                    options.width > 190 ||
                    !Number.isInteger(options.height) ||
                    options.height < 25 ||
                    options.height > 150
                ) {
                    frappe.msgprint(
                        __("Invalid label dimensions")
                    );
                    return;
                }

                if (
                    !Number.isInteger(options.copies) ||
                    options.copies < 1 ||
                    options.copies > 100 ||
                    names.length * options.copies > 500
                ) {
                    frappe.msgprint(
                        __("Invalid number of labels")
                    );
                    return;
                }

                const selections = names.map(name => {
                    const selection = {name};

                    if (
                        isItem &&
                        names.length === 1 &&
                        values.barcode
                    ) {
                        selection.barcode = values.barcode;
                    }

                    return selection;
                });

                busy = true;
                dialog.get_primary_btn().prop(
                    "disabled", true
                );

                frappe.dom.freeze(
                    __("Generating labels")
                );

                try {
                    await download({
                        kind,
                        selections,
                        options,
                        output_format:
                            values.output_format.toLowerCase(),
                    });

                    dialog.hide();

                    frappe.show_alert({
                        message: __("Labels generated"),
                        indicator: "green",
                    });
                } catch (error) {
                    frappe.msgprint({
                        title: __("Label generation failed"),
                        message: frappe.utils.escape_html(
                            error.message
                        ),
                        indicator: "red",
                    });
                } finally {
                    busy = false;

                    dialog.get_primary_btn().prop(
                        "disabled", false
                    );

                    frappe.dom.unfreeze();
                }
            },
        });

        dialog.show();
    };

    warehouse_labels.register_list_action = function (
        doctype,
        kind
    ) {
        const settings =
            frappe.listview_settings[doctype] || {};

        if (settings._warehouse_labels_registered) {
            return;
        }

        const originalOnload = settings.onload;

        settings.onload = function (listview) {
            const result = originalOnload
                ? originalOnload.apply(this, arguments)
                : undefined;

            if (!listview._warehouse_labels_action) {
                listview.page.add_action_item(
                    __("Print labels"),
                    () => {
                        const names = listview.get_checked_items(true);

                        warehouse_labels.open_dialog(
                            kind,
                            names
                        );
                    }
                );

                listview._warehouse_labels_action = true;
            }

            return result;
        };

        settings._warehouse_labels_registered = true;

        frappe.listview_settings[doctype] = settings;
    };
})();
