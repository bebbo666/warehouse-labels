"""Permission-aware warehouse generator endpoints."""

import frappe
from frappe import _

from warehouse_labels.services.locations import (
    PRESETS,
    build_plan,
    apply_plan,
)


def require_authenticated_user():
    if frappe.session.user == "Guest":
        frappe.throw(
            _("Authentication required"),
            frappe.PermissionError,
        )


def parse_configuration(configuration):
    configuration = frappe.parse_json(configuration)

    if not isinstance(configuration, dict):
        frappe.throw(_("Invalid configuration"))

    return configuration


@frappe.whitelist(methods=["GET", "POST"])
def get_defaults(parent_warehouse):
    require_authenticated_user()

    from warehouse_labels.services.locations import (
        resolve_account,
        get_physical_depth,
        get_location_prefix,
        MAX_PHYSICAL_DEPTH,
    )

    parent = frappe.get_doc(
        "Warehouse", parent_warehouse
    )

    parent.check_permission("read")

    if not frappe.has_permission(
        "Warehouse", ptype="create"
    ):
        frappe.throw(
            _("Not permitted to create warehouses"),
            frappe.PermissionError,
        )

    if parent.disabled or not parent.is_group:
        frappe.throw(
            _("Select an enabled warehouse group")
        )

    depth = get_physical_depth(parent)

    if depth >= MAX_PHYSICAL_DEPTH:
        frappe.throw(
            _("Maximum physical warehouse depth exceeded")
        )

    return {
        "company": parent.company,
        "account": resolve_account(parent),
        "presets": PRESETS,
        "prefix": get_location_prefix(parent),
        "physical_depth": depth,
        "remaining_depth": MAX_PHYSICAL_DEPTH - depth,
    }


@frappe.whitelist(methods=["POST"])
def preview(parent_warehouse, configuration):
    require_authenticated_user()

    return build_plan(
        parent_warehouse,
        parse_configuration(configuration),
    )


@frappe.whitelist(methods=["POST"])
def create(
    parent_warehouse,
    configuration,
    expected_hash,
):
    require_authenticated_user()

    return apply_plan(
        parent_warehouse,
        parse_configuration(configuration),
        expected_hash,
    )
