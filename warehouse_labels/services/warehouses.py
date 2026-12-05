import frappe
from frappe import _
from erpnext.stock.utils import scan_barcode

from warehouse_labels.services.labels import Label


def get_warehouse_label(name):
    doc = frappe.get_doc("Warehouse", name)
    doc.check_permission("read")

    if doc.disabled or doc.is_group:
        frappe.throw(_("Select an enabled leaf warehouse"))

    result = scan_barcode(
        search_value=doc.name,
        ctx={"company": doc.company},
    )

    if result.get("warehouse") != doc.name:
        frappe.throw(_("Warehouse does not resolve through the native scanner"))

    return Label(
        title=doc.warehouse_name or doc.name,
        description=doc.parent_warehouse or "",
        code=doc.name,
    )
