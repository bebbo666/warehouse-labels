frappe.pages["warehouse-labels-home"].on_page_load = function(wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __("Warehouse Labels"),
        single_column: true
    });

    const root = $('<div class="wl-dashboard">')
        .appendTo(page.main);

    root.append(`
        <style>
            .wl-dashboard {
                max-width: 1440px;
                margin: 0 auto;
                padding: 24px 4px 40px;
                color: var(--text-color);
                font-size: 14px;
                line-height: 1.5;
            }

            .wl-dashboard * {
                box-sizing: border-box;
            }

            .wl-dashboard .wl-section {
                margin-bottom: 32px;
            }

            .wl-dashboard .wl-heading {
                font-size: 16px;
                font-weight: 600;
                margin: 0 0 16px;
                color: var(--heading-color, var(--text-color));
            }

            .wl-dashboard .wl-grid {
                display: grid;
                grid-template-columns: repeat(4, minmax(0, 1fr));
                gap: 16px;
            }

            .wl-dashboard .wl-actions {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }

            .wl-dashboard .wl-card {
                display: block;
                min-width: 0;
                padding: 20px;
                border: 1px solid var(--border-color);
                border-radius: 10px;
                background: var(--card-bg, var(--fg-color));
                color: var(--text-color);
                text-decoration: none;
            }

            .wl-dashboard a.wl-card:hover {
                background: var(--control-bg);
                text-decoration: none;
                color: var(--text-color);
            }

            .wl-dashboard .wl-caption {
                font-size: 12px;
                color: var(--text-muted);
                margin-bottom: 8px;
            }

            .wl-dashboard .wl-number {
                font-size: 32px;
                font-weight: 600;
                line-height: 1.2;
                font-variant-numeric: tabular-nums;
            }

            .wl-dashboard .wl-action {
                display: flex;
                align-items: center;
                gap: 16px;
            }

            .wl-dashboard .wl-action-icon {
                display: flex;
                align-items: center;
                justify-content: center;
                width: 42px;
                height: 42px;
                flex-shrink: 0;
                border-radius: 8px;
                background: var(--control-bg);
            }

            .wl-dashboard .wl-action-title {
                font-size: 14px;
                font-weight: 600;
            }

            .wl-dashboard .wl-action-description {
                margin-top: 4px;
                font-size: 12px;
                color: var(--text-muted);
            }

            .wl-dashboard .wl-section-header {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 12px;
                margin-bottom: 16px;
            }

            .wl-dashboard .wl-section-header .wl-heading {
                margin: 0;
            }

            .wl-dashboard .wl-table-container {
                border: 1px solid var(--border-color);
                border-radius: 10px;
                background: var(--card-bg, var(--fg-color));
                overflow-x: auto;
            }

            .wl-dashboard .wl-table {
                width: 100%;
                border-collapse: collapse;
                margin: 0;
                text-align: left;
            }

            .wl-dashboard .wl-table th {
                padding: 12px 18px;
                background: var(--subtle-fg, var(--control-bg));
                color: var(--text-muted);
                font-size: 12px;
                font-weight: 500;
                white-space: nowrap;
            }

            .wl-dashboard .wl-table td {
                padding: 16px 18px;
                border-top: 1px solid var(--border-color);
                vertical-align: middle;
                font-size: 13px;
            }

            .wl-dashboard .wl-table .wl-right {
                text-align: right;
            }

            .wl-dashboard .wl-job-link {
                font-weight: 600;
                white-space: nowrap;
            }

            .wl-dashboard .wl-empty {
                padding: 28px;
                text-align: center;
                color: var(--text-muted);
            }

            .wl-dashboard .wl-status {
                display: inline-flex;
                align-items: center;
                gap: 6px;
                white-space: nowrap;
                font-size: 12px;
            }

            .wl-dashboard .wl-dot {
                width: 7px;
                height: 7px;
                border-radius: 50%;
                background: currentColor;
                flex-shrink: 0;
            }

            .wl-dashboard .wl-green {
                color: var(--green-600, #238636);
            }

            .wl-dashboard .wl-orange {
                color: var(--orange-600, #b7791f);
            }

            .wl-dashboard .wl-red {
                color: var(--red-600, #c53030);
            }

            .wl-dashboard .wl-blue {
                color: var(--blue-600, #3182ce);
            }

            .wl-dashboard .wl-gray {
                color: var(--text-muted);
            }

            @media (max-width: 1100px) {
                .wl-dashboard .wl-grid {
                    grid-template-columns:
                        repeat(2, minmax(0, 1fr));
                }
            }

            @media (max-width: 600px) {
                .wl-dashboard {
                    padding-top: 12px;
                }

                .wl-dashboard .wl-actions {
                    grid-template-columns: 1fr;
                }

                .wl-dashboard .wl-card {
                    padding: 14px;
                }

                .wl-dashboard .wl-number {
                    font-size: 26px;
                }

                .wl-dashboard .wl-table th,
                .wl-dashboard .wl-table td {
                    padding: 12px;
                }
            }
        </style>
    `);

    const content = $("<div>").appendTo(root);

    let loading = false;

    const routes = {
        "Label Print Job": "label-print-job",
        "Item": "item",
        "Warehouse": "warehouse",
        "Label Layout": "label-layout",
        "Label Printer Profile": "label-printer-profile",
        "Label Print Server": "label-print-server",
        "Warehouse Label Settings": "warehouse-label-settings"
    };

    function section(title) {
        const element = $('<section class="wl-section">')
            .appendTo(content);

        $('<h3 class="wl-heading">')
            .text(__(title))
            .appendTo(element);

        return element;
    }

    function link(doctype, name) {
        const base = "/desk/" + routes[doctype];

        return name
            ? base + "/" + encodeURIComponent(name)
            : base;
    }

    function metric(parent, title, value, doctype, color) {
        const card = $('<a class="wl-card">')
            .attr("href", link(doctype))
            .appendTo(parent);

        $('<div class="wl-caption">')
            .text(__(title))
            .appendTo(card);

        $('<div class="wl-number">')
            .addClass(color || "")
            .text(value)
            .appendTo(card);
    }

    function action(parent, doctype, title, description, icon) {
        const card = $('<a class="wl-card wl-action">')
            .attr("href", link(doctype))
            .appendTo(parent);

        const iconBox = $('<div class="wl-action-icon">')
            .appendTo(card);

        iconBox.html(frappe.utils.icon(icon, "lg"));

        const textBox = $("<div>").appendTo(card);

        $('<div class="wl-action-title">')
            .text(__(title))
            .appendTo(textBox);

        $('<div class="wl-action-description">')
            .text(__(description))
            .appendTo(textBox);
    }

    function statusCell(parent, state) {
        const colors = {
            Completed: "wl-green",
            Accepted: "wl-blue",
            Processing: "wl-blue",
            Submitting: "wl-blue",
            Pending: "wl-orange",
            Held: "wl-orange",
            Unknown: "wl-orange",
            Stopped: "wl-red",
            Aborted: "wl-red",
            Canceled: "wl-gray"
        };

        const status = $('<span class="wl-status">')
            .addClass(colors[state] || "wl-gray")
            .appendTo(parent);

        $('<span class="wl-dot">').appendTo(status);

        $("<span>")
            .text(__(state || "Unknown"))
            .appendTo(status);
    }

    function render(data) {
        content.empty();

        const allowed = new Set(data.links || []);
        const counts = data.counts || {};

        const overview = section("Overview");

        const metrics = $('<div class="wl-grid">')
            .appendTo(overview);

        if (allowed.has("Label Print Job")) {
            metric(
                metrics, "Completed Print Jobs",
                counts.Completed || 0,
                "Label Print Job", "wl-green"
            );

            metric(
                metrics, "Open Print Jobs",
                counts.Open || 0,
                "Label Print Job"
            );
        }

        if (allowed.has("Label Printer Profile")) {
            metric(
                metrics, "Printer Profiles",
                counts["Label Printer Profile"] || 0,
                "Label Printer Profile"
            );
        }

        if (allowed.has("Label Layout")) {
            metric(
                metrics, "Label Layouts",
                counts["Label Layout"] || 0,
                "Label Layout"
            );
        }

        const printing = section("Create Labels");

        const printActions =
            $('<div class="wl-grid wl-actions">')
                .appendTo(printing);

        if (allowed.has("Item")) {
            action(
                printActions,
                "Item",
                "Item Labels",
                "Print Item Labels",
                "stock"
            );
        }

        if (allowed.has("Warehouse")) {
            action(
                printActions,
                "Warehouse",
                "Storage Locations",
                "Manage Locations and Labels",
                "folder-normal"
            );
        }

        if (!printActions.children().length) {
            printing.remove();
        }

        if (allowed.has("Label Print Job")) {
            const recent = $('<section class="wl-section">')
                .appendTo(content);

            const header =
                $('<div class="wl-section-header">')
                    .appendTo(recent);

            $('<h3 class="wl-heading">')
                .text(__("Recent Print Jobs"))
                .appendTo(header);

            $("<a>")
                .attr("href", link("Label Print Job"))
                .text(__("View All"))
                .appendTo(header);

            const container =
                $('<div class="wl-table-container">')
                    .appendTo(recent);

            const jobs = data.jobs || [];

            if (!jobs.length) {
                $('<div class="wl-empty">')
                    .text(__("No Print Jobs"))
                    .appendTo(container);
            } else {
                const table = $('<table class="wl-table">')
                    .appendTo(container);

                const head = $("<tr>")
                    .appendTo($("<thead>").appendTo(table));

                [
                    "Print Job",
                    "Label Printer Profile",
                    "Status",
                    "Label Count"
                ].forEach((title, index) => {
                    $("<th>")
                        .toggleClass("wl-right", index === 3)
                        .text(__(title))
                        .appendTo(head);
                });

                const body = $("<tbody>").appendTo(table);

                jobs.forEach(job => {
                    const row = $("<tr>").appendTo(body);

                    $('<a class="wl-job-link">')
                        .attr(
                            "href",
                            link("Label Print Job", job.name)
                        )
                        .text(job.cups_job_id || job.name)
                        .appendTo($("<td>").appendTo(row));

                    $("<td>")
                        .text(job.printer_profile || "")
                        .appendTo(row);

                    statusCell(
                        $("<td>").appendTo(row),
                        job.job_state
                    );

                    $('<td class="wl-right">')
                        .text(job.label_count || 0)
                        .appendTo(row);
                });
            }
        }

        const config = section("Configuration");

        const configActions =
            $('<div class="wl-grid wl-actions">')
                .appendTo(config);

        [
            [
                "Label Layout",
                "Label Layouts",
                "Configure Label Formats",
                "file"
            ],
            [
                "Label Printer Profile",
                "Printer Profiles",
                "Configure Printers and Media",
                "printer"
            ],
            [
                "Label Print Server",
                "Print Servers",
                "Manage Print Servers",
                "setting"
            ],
            [
                "Warehouse Label Settings",
                "Label Settings",
                "Configure Defaults and Locations",
                "setting"
            ]
        ].forEach(([dt, title, description, icon]) => {
            if (allowed.has(dt)) {
                action(
                    configActions,
                    dt,
                    title,
                    description,
                    icon
                );
            }
        });

        if (!configActions.children().length) {
            config.remove();
        }
    }

    async function refresh() {
        if (loading) return;

        loading = true;

        try {
            const response = await frappe.call({
                method: "warehouse_labels.api.dashboard.overview",
                type: "GET"
            });

            render(response.message || {});
        } catch (error) {
            content.empty();

            $('<div class="wl-empty">')
                .text(__("Dashboard could not be loaded"))
                .appendTo(content);

            console.error(error);
        } finally {
            loading = false;
        }
    }

    page.set_secondary_action(
        __("Refresh"),
        refresh,
        "refresh"
    );

    wrapper.wl_refresh = refresh;
    refresh();
};

frappe.pages["warehouse-labels-home"].on_page_show = function(wrapper) {
    if (wrapper.wl_refresh) {
        wrapper.wl_refresh();
    }
};
