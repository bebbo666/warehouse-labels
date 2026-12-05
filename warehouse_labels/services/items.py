import frappe
from frappe import _
from erpnext.stock.utils import scan_barcode

from warehouse_labels.services.labels import Label


def get_item_label(name, selected_barcode=None):
    doc = frappe.get_doc("Item", name)
    doc.check_permission("read")

    if doc.disabled or doc.has_variants:
        frappe.throw(_("Disabled items and variant templates are not supported"))

    registered = list(dict.fromkeys(
        row.barcode for row in doc.barcodes if row.barcode
    ))

    if not registered:
        frappe.throw(_("No registered barcode for item {0}").format(name))

    if selected_barcode:
        if selected_barcode not in registered:
            frappe.throw(_("Barcode is not registered for this item"))

        code = selected_barcode
    else:
        code = name if name in registered else registered[0]

    result = scan_barcode(search_value=code)

    if result.get("item_code") != doc.name:
        frappe.throw(_("Barcode does not resolve to the selected item"))

    return Label(
        title=doc.name,
        description=doc.item_name or doc.name,
        code=code,
    )
