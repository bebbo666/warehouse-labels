import frappe


def has_app_permission():
    if frappe.session.user == "Guest":
        return False

    return bool(
        frappe.has_permission(
            "Label Printer Profile",
            ptype="read",
        )
    )
