"""Internal access to Warehouse Labels configuration."""

import frappe


def get_settings():
    return frappe.get_single("Warehouse Label Settings")


def get_root_name(company):
    settings = get_settings()

    return next(
        (
            row.warehouse
            for row in settings.physical_roots
            if row.company == company
        ),
        None,
    )


def get_prefix(warehouse):
    settings = get_settings()

    return next(
        (
            row.prefix
            for row in settings.location_prefixes
            if row.warehouse == warehouse
        ),
        None,
    )
