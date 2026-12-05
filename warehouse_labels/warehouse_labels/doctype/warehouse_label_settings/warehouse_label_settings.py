import re

import frappe
from frappe import _
from frappe.model.document import Document


class WarehouseLabelSettings(Document):
    def validate(self):
        companies = set()
        warehouses = set()

        for row in self.physical_roots:
            if row.company in companies:
                frappe.throw(_("Duplicate company warehouse root"))

            companies.add(row.company)

            warehouse = frappe.get_doc(
                "Warehouse", row.warehouse
            )

            if (
                warehouse.company != row.company
                or warehouse.disabled
                or not warehouse.is_group
            ):
                frappe.throw(_("Invalid physical warehouse root"))

        for row in self.location_prefixes:
            if row.warehouse in warehouses:
                frappe.throw(_("Duplicate warehouse prefix"))

            warehouses.add(row.warehouse)

            if not re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9_-]{0,29}",
                row.prefix or "",
            ):
                frappe.throw(_("Invalid location prefix"))

        for fieldname, kind in (
            ("default_item_layout", "Item"),
            ("default_warehouse_layout", "Warehouse"),
        ):
            name = self.get(fieldname)

            if name:
                layout = frappe.get_doc(
                    "Label Layout", name
                )

                if (
                    not layout.enabled
                    or layout.label_kind not in ("Any", kind)
                ):
                    frappe.throw(_("Invalid default label layout"))

        if self.default_printer_profile:
            if not frappe.db.get_value(
                "Label Printer Profile",
                self.default_printer_profile,
                "enabled",
            ):
                frappe.throw(_("Printer profile is disabled"))
