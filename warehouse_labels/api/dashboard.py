import frappe
from warehouse_labels.api.permission import has_app_permission

@frappe.whitelist(methods=["GET"])
def overview():
    if not has_app_permission():
        frappe.throw("Not permitted", frappe.PermissionError)
    result = {"links": [], "counts": {}, "jobs": []}
    for dt in ("Label Print Job", "Warehouse", "Item", "Label Layout", "Label Printer Profile", "Label Print Server", "Warehouse Label Settings"):
        if frappe.has_permission(dt, ptype="read"):
            result["links"].append(dt)
    for dt in ("Label Layout", "Label Printer Profile"):
        if dt in result["links"]:
            result["counts"][dt] = frappe.get_list(dt, fields=[{"COUNT": "*", "as": "total"}])[0].total
    if "Label Print Job" in result["links"]:
        result["jobs"] = frappe.get_list("Label Print Job", fields=["name", "cups_job_id", "job_state", "printer_profile", "label_count"], order_by="creation desc", limit_page_length=10)
        for state in ("Completed", "Open"):
            filters = {"job_state": "Completed"} if state == "Completed" else {"job_state": ["not in", ["Completed", "Canceled", "Aborted"]]}
            result["counts"][state] = frappe.get_list("Label Print Job", filters=filters, fields=[{"COUNT": "*", "as": "total"}])[0].total
    return result
