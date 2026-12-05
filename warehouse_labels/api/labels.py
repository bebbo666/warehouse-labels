import frappe

from frappe import _

from warehouse_labels.services.items import get_item_label
from warehouse_labels.services.warehouses import get_warehouse_label
from warehouse_labels.services.labels import LabelOptions
from warehouse_labels.rendering.pdf import render_pdf
from warehouse_labels.rendering.zpl import render_zpl


def require_user():
    if frappe.session.user == "Guest":
        frappe.throw(
            _("Authentication required"),
            frappe.PermissionError,
        )


def parse_object(value):
    if isinstance(value, str):
        return frappe.parse_json(value)

    return value


@frappe.whitelist(methods=["GET"])
def search(kind, query="", company=None):
    require_user()

    query = str(query or "").strip()[:100]

    if kind == "item":
        rows = frappe.get_list(
            "Item",
            filters={
                "disabled": 0,
                "has_variants": 0,
            },
            or_filters=[
                ["name", "like", f"%{query}%"],
                ["item_name", "like", f"%{query}%"],
            ],
            fields=["name", "item_name"],
            limit_page_length=30,
            order_by="name asc",
        )

        return [
            {
                "name": row.name,
                "description": row.item_name,
            }
            for row in rows
        ]

    if kind == "warehouse":
        filters = {
            "disabled": 0,
            "is_group": 0,
        }

        if company:
            filters["company"] = company

        rows = frappe.get_list(
            "Warehouse",
            filters=filters,
            or_filters=[
                ["name", "like", f"%{query}%"],
                ["warehouse_name", "like", f"%{query}%"],
            ],
            fields=["name", "warehouse_name", "company"],
            limit_page_length=30,
            order_by="name asc",
        )

        return [
            {
                "name": row.name,
                "description": row.warehouse_name,
                "company": row.company,
            }
            for row in rows
        ]

    frappe.throw(_("Invalid label type"))


@frappe.whitelist(methods=["GET"])
def get_barcodes(item):
    require_user()

    doc = frappe.get_doc("Item", item)
    doc.check_permission("read")

    if doc.disabled or doc.has_variants:
        frappe.throw(_("Invalid item"))

    return [
        row.barcode
        for row in doc.barcodes
        if row.barcode
    ]


@frappe.whitelist(methods=["POST"])
def generate(kind, selections, options, output_format="pdf"):
    require_user()

    selections = parse_object(selections)
    options = parse_object(options)

    if not isinstance(selections, list):
        frappe.throw(_("Invalid selection"))

    if not isinstance(options, dict):
        frappe.throw(_("Invalid label options"))

    if not 1 <= len(selections) <= 100:
        frappe.throw(_("Select between 1 and 100 records"))

    if kind not in ("item", "warehouse"):
        frappe.throw(_("Invalid label type"))

    if output_format not in ("pdf", "zpl"):
        frappe.throw(_("Invalid output format"))

    try:
        config = LabelOptions(**options)

        if len(selections) * config.copies > 500:
            raise ValueError("Maximum 500 labels per request")

        labels = []

        for selection in selections:
            if not isinstance(selection, dict):
                raise ValueError("Invalid selection entry")

            name = selection.get("name")

            if not isinstance(name, str) or not name:
                raise ValueError("Missing document name")

            if kind == "item":
                label = get_item_label(
                    name,
                    selection.get("barcode"),
                )
            else:
                label = get_warehouse_label(name)

            labels.append(label)

        if output_format == "pdf":
            content = render_pdf(labels, config)
            mime = "application/pdf"
        else:
            content = render_zpl(labels, config)
            mime = "application/octet-stream"

    except (ValueError, TypeError) as exc:
        frappe.throw(str(exc))

    frappe.local.response.filename = (
        f"{kind}-labels-{config.width}x{config.height}"
        f"-{config.dpi}dpi.{output_format}"
    )

    frappe.local.response.filecontent = content
    frappe.local.response.content_type = mime
    frappe.local.response.type = "download"
