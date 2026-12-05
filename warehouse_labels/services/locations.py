"""Generate native ERPNext warehouse locations."""

import hashlib
import json
import re
import string

import frappe
from frappe import _
from frappe.utils import cint


MAX_LOCATIONS = 500

PRESETS = {
    "shelf": {
        "group": "{prefix}-R{unit:02d}",
        "leaf": "{prefix}-R{unit:02d}-F{slot:02d}",
    },
    "cabinet": {
        "group": "{prefix}-S{unit:02d}",
        "leaf": "{prefix}-S{unit:02d}-F{slot:02d}",
    },
    "drawer": {
        "group": "{prefix}-S{unit:02d}",
        "leaf": "{prefix}-S{unit:02d}-D{slot:02d}",
    },
    "box": {
        "group": "{prefix}-K{unit:03d}",
        "leaf": "{prefix}-K{index:03d}",
    },
    "container": {
        "group": "{prefix}-B{unit:03d}",
        "leaf": "{prefix}-B{index:03d}",
    },
}

ALLOWED_FIELDS = {
    "prefix", "unit", "slot", "index"
}


def fail(message):
    frappe.throw(message)


def bounded_integer(value, minimum, maximum):
    if isinstance(value, bool):
        fail(_("Invalid number"))

    if not re.fullmatch(r"[0-9]+", str(value)):
        fail(_("Invalid number"))

    value = int(value)

    if not minimum <= value <= maximum:
        fail(_("Number outside permitted range"))

    return value


def format_location(pattern, values):
    pattern = str(pattern or "")

    if not pattern or len(pattern) > 100:
        fail(_("Invalid numbering pattern"))

    try:
        for literal, field, spec, conversion in (
            string.Formatter().parse(pattern)
        ):
            if field is None:
                continue

            if field not in ALLOWED_FIELDS or conversion:
                fail(_("Invalid numbering placeholder"))

            if field == "prefix":
                if spec:
                    fail(_("Invalid prefix format"))
            elif spec and not re.fullmatch(
                r"(?:d|0[1-6]d)", spec
            ):
                fail(_("Invalid number format"))

        result = pattern.format(**values).strip()

    except (ValueError, KeyError, TypeError):
        fail(_("Invalid numbering pattern"))

    if not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}",
        result,
    ):
        fail(_("Invalid warehouse location code"))

    return result


def build_location_codes(
    prefix,
    units,
    slots,
    start_unit=1,
    start_slot=1,
    hierarchical=True,
    preset="shelf",
    group_pattern=None,
    leaf_pattern=None,
):
    prefix = str(prefix or "").strip()

    if not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]{0,29}",
        prefix,
    ):
        fail(_("Invalid location prefix"))

    units = bounded_integer(units, 1, MAX_LOCATIONS)
    slots = bounded_integer(slots, 1, MAX_LOCATIONS)

    start_unit = bounded_integer(
        start_unit, 1, 999999
    )
    start_slot = bounded_integer(
        start_slot, 1, 999999
    )

    hierarchical = bool(cint(hierarchical))

    total = units * slots

    if hierarchical:
        total += units

    if total > MAX_LOCATIONS:
        fail(_("Too many warehouse locations"))

    if preset not in PRESETS and preset != "custom":
        fail(_("Invalid numbering preset"))

    if preset in ("box", "container") and hierarchical:
        fail(_("Use flat structure for boxes and containers"))

    defaults = PRESETS.get(preset, {})

    group_pattern = (
        group_pattern or defaults.get("group")
    )
    leaf_pattern = (
        leaf_pattern or defaults.get("leaf")
    )

    result = []
    used = set()

    def add(code, parent_code, is_group):
        key = code.casefold()

        if key in used:
            fail(
                _("Duplicate generated location: {0}")
                .format(code)
            )

        used.add(key)

        result.append({
            "code": code,
            "parent_code": parent_code,
            "is_group": int(is_group),
        })

    index = start_unit

    for unit in range(start_unit, start_unit + units):
        group = None

        if hierarchical:
            group = format_location(
                group_pattern,
                {
                    "prefix": prefix,
                    "unit": unit,
                    "slot": start_slot,
                    "index": index,
                },
            )

            add(group, None, True)

        for slot in range(start_slot, start_slot + slots):
            code = format_location(
                leaf_pattern,
                {
                    "prefix": prefix,
                    "unit": unit,
                    "slot": slot,
                    "index": index,
                },
            )

            add(code, group, False)

            index += 1

    return result


def resolve_account(parent, requested_account=None):
    account = requested_account

    if not account:
        current = parent
        visited = set()

        while current:
            if current.name in visited:
                fail(_("Invalid warehouse hierarchy"))

            visited.add(current.name)

            if current.get("account"):
                account = current.account
                break

            current = (
                frappe.get_doc(
                    "Warehouse",
                    current.parent_warehouse,
                )
                if current.parent_warehouse
                else None
            )

    if not account:
        account = frappe.db.get_value(
            "Company",
            parent.company,
            "default_inventory_account",
        )

    if not account:
        fail(_("Select a stock account"))

    doc = frappe.get_doc("Account", account)
    doc.check_permission("read")

    if (
        doc.company != parent.company
        or doc.is_group
        or doc.account_type != "Stock"
        or doc.get("disabled")
    ):
        fail(_("Invalid stock account"))

    return doc.name


def build_plan(parent_warehouse, configuration):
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
        fail(_("Select an enabled warehouse group"))

    company = frappe.get_doc(
        "Company", parent.company
    )

    company.check_permission("read")

    account = resolve_account(
        parent,
        configuration.get("account"),
    )

    codes = build_location_codes(
        prefix=configuration.get("prefix"),
        units=configuration.get("units", 1),
        slots=configuration.get("slots", 1),
        start_unit=configuration.get("start_unit", 1),
        start_slot=configuration.get("start_slot", 1),
        hierarchical=configuration.get("hierarchical", 1),
        preset=configuration.get("preset", "shelf"),
        group_pattern=configuration.get("group_pattern"),
        leaf_pattern=configuration.get("leaf_pattern"),
    )

    rows = []
    names = {}

    for code in codes:
        name = f"{code['code']} - {company.abbr}"

        parent_name = (
            names[code["parent_code"]]
            if code["parent_code"]
            else parent.name
        )

        names[code["code"]] = name

        row = {
            "name": name,
            "warehouse_name": code["code"],
            "parent_warehouse": parent_name,
            "company": company.name,
            "is_group": code["is_group"],
            "account": (
                None if code["is_group"] else account
            ),
            "status": "create",
            "conflicts": [],
        }

        if frappe.db.exists("Warehouse", name):
            existing = frappe.get_doc(
                "Warehouse", name
            )

            existing.check_permission("read")

            for field in (
                "warehouse_name",
                "parent_warehouse",
                "company",
                "is_group",
                "account",
            ):
                actual = existing.get(field)
                expected = row[field]

                if field == "account":
                    actual = actual or None

                if actual != expected:
                    row["conflicts"].append(field)

            if existing.disabled:
                row["conflicts"].append("disabled")

            row["status"] = (
                "conflict"
                if row["conflicts"]
                else "skip"
            )

        rows.append(row)

    payload = {
        "parent": parent.name,
        "company": company.name,
        "account": account,
        "rows": rows,
    }

    digest = hashlib.sha256(
        json.dumps(
            payload,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()

    return {
        **payload,
        "plan_hash": digest,
        "summary": {
            "total": len(rows),
            "create": sum(
                row["status"] == "create"
                for row in rows
            ),
            "skip": sum(
                row["status"] == "skip"
                for row in rows
            ),
            "conflict": sum(
                row["status"] == "conflict"
                for row in rows
            ),
            "groups": sum(
                row["is_group"] for row in rows
            ),
            "locations": sum(
                not row["is_group"] for row in rows
            ),
        },
    }


def apply_plan(
    parent_warehouse,
    configuration,
    expected_hash,
):
    savepoint = "warehouse_labels_create_locations"

    frappe.db.savepoint(savepoint)

    try:
        # Serialize requests for the same parent.
        frappe.db.sql(
            """
            SELECT name
            FROM `tabWarehouse`
            WHERE name = %s
            FOR UPDATE
            """,
            (parent_warehouse,),
        )

        plan = build_plan(
            parent_warehouse, configuration
        )

        if plan["plan_hash"] != expected_hash:
            fail(
                _("Warehouse plan changed. Refresh preview.")
            )

        if plan["summary"]["conflict"]:
            fail(_("Resolve warehouse conflicts first"))

        created = []
        printable = []
        skipped = []

        for row in plan["rows"]:
            if row["status"] == "skip":
                skipped.append(row["name"])
                continue

            doc = frappe.get_doc({
                "doctype": "Warehouse",
                "warehouse_name": row["warehouse_name"],
                "parent_warehouse": row["parent_warehouse"],
                "company": row["company"],
                "is_group": row["is_group"],
                "account": row["account"],
                "disabled": 0,
            })

            # Native validation and permissions.
            doc.insert()

            doc.reload()

            if doc.name != row["name"]:
                fail(_("Unexpected warehouse name"))

            for field in (
                "parent_warehouse",
                "company",
                "is_group",
            ):
                if doc.get(field) != row[field]:
                    fail(_("Warehouse verification failed"))

            if not doc.is_group:
                if doc.account != row["account"]:
                    fail(_("Stock account verification failed"))

                printable.append(doc.name)

            if not doc.lft < doc.rgt:
                fail(_("Warehouse hierarchy verification failed"))

            created.append(doc.name)

        return {
            "created": created,
            "skipped": skipped,
            "printable": printable,
            "summary": plan["summary"],
        }

    except Exception:
        frappe.db.rollback(save_point=savepoint)
        raise
