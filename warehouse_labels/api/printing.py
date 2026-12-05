"""Profile-based label printing and preview."""

from base64 import b64encode
from dataclasses import replace
from math import isfinite

import frappe
from frappe import _
from frappe.utils import cint, flt

from warehouse_labels.services.items import get_item_label
from warehouse_labels.services.warehouses import get_warehouse_label
from warehouse_labels.services.configuration import get_settings

from warehouse_labels.rendering.raster import (
    RasterOptions,
    DIRECTIONS,
    render_label,
)

from warehouse_labels.rendering.output import (
    render_batch,
    export_pdf,
    export_png,
    export_zpl,
    validate_copies,
)


MAX_LABELS = 500

OVERRIDES = {
    "width_mm",
    "height_mm",
    "symbology",
    "show_title",
    "show_description",
    "show_code",
    "title_font_pt",
    "description_font_pt",
    "code_font_pt",
    "arrow_direction",
    "arrow_position",
    "arrow_size_mm",
}

NUMERIC_FIELDS = {
    "width_mm",
    "height_mm",
    "title_font_pt",
    "description_font_pt",
    "code_font_pt",
    "arrow_size_mm",
}

BOOLEAN_FIELDS = {
    "show_title",
    "show_description",
    "show_code",
}


def require_user():
    if frappe.session.user == "Guest":
        frappe.throw(
            _("Authentication required"),
            frappe.PermissionError,
        )


def parse(value, expected_type):
    if isinstance(value, str):
        value = frappe.parse_json(value)

    if not isinstance(value, expected_type):
        raise ValueError("Invalid request data")

    return value


def validate_kind(kind):
    if kind not in ("item", "warehouse"):
        raise ValueError("Invalid label kind")


def get_profile(name):
    profile = frappe.get_doc(
        "Label Printer Profile", name
    )

    profile.check_permission("read")

    if not profile.enabled:
        raise ValueError("Printer profile is disabled")

    return profile


def get_layout(name, kind):
    validate_kind(kind)

    layout = frappe.get_doc(
        "Label Layout", name
    )

    layout.check_permission("read")

    if not layout.enabled:
        raise ValueError("Label layout is disabled")

    if layout.label_kind not in (
        "Any", kind.capitalize()
    ):
        raise ValueError(
            "Layout is incompatible with label kind"
        )

    return layout


def profile_data(profile):
    return {
        "name": profile.name,
        "printer_model": profile.printer_model,
        "dpi": cint(profile.dpi),
        "medium": profile.medium,
        "output_format": profile.output_format,
        "max_width_mm": flt(profile.max_width_mm),
        "max_height_mm": flt(profile.max_height_mm),
        "margin_left_mm": flt(profile.margin_left_mm),
        "margin_right_mm": flt(profile.margin_right_mm),
        "margin_top_mm": flt(profile.margin_top_mm),
        "margin_bottom_mm": flt(profile.margin_bottom_mm),
        "cups_queue": profile.cups_queue or "",
    }


def layout_data(layout):
    result = {
        "name": layout.name,
        "printer_profile": layout.printer_profile,
        "label_kind": layout.label_kind,
    }

    for field in OVERRIDES:
        value = layout.get(field)

        if field in NUMERIC_FIELDS:
            value = flt(value)

        elif field in BOOLEAN_FIELDS:
            value = bool(cint(value))

        result[field] = value

    return result


@frappe.whitelist(methods=["GET"])
def get_defaults(kind):
    require_user()
    validate_kind(kind)

    settings = get_settings()

    profiles = frappe.get_list(
        "Label Printer Profile",
        filters={"enabled": 1},
        fields=["name"],
        order_by="name asc",
        limit_page_length=0,
    )

    layouts = frappe.get_list(
        "Label Layout",
        filters={
            "enabled": 1,
            "label_kind": [
                "in",
                ["Any", kind.capitalize()],
            ],
        },
        fields=["name"],
        order_by="name asc",
        limit_page_length=0,
    )

    profile_list = [
        profile_data(get_profile(row.name))
        for row in profiles
    ]

    layout_list = [
        layout_data(get_layout(row.name, kind))
        for row in layouts
    ]

    default_layout = settings.get(
        f"default_{kind}_layout"
    )

    return {
        "profiles": profile_list,
        "layouts": layout_list,
        "default_profile": (
            settings.default_printer_profile
        ),
        "default_layout": default_layout,
        "arrow_directions": [
            "None", *DIRECTIONS
        ],
    }


def build_options(profile, layout, overrides):
    if set(overrides) - OVERRIDES:
        raise ValueError(
            "Unknown label option"
        )

    values = layout_data(layout)

    values = {
        field: values[field]
        for field in OVERRIDES
    }

    for field, value in overrides.items():
        if field in NUMERIC_FIELDS:
            if isinstance(value, bool):
                raise ValueError(
                    "Invalid numeric option"
                )

            value = float(value)

            if not isfinite(value):
                raise ValueError(
                    "Invalid numeric option"
                )

        elif field in BOOLEAN_FIELDS:
            if type(value) not in (bool, int):
                raise ValueError(
                    "Invalid boolean option"
                )

            if value not in (0, 1):
                raise ValueError(
                    "Invalid boolean option"
                )

            value = bool(value)

        elif not isinstance(value, str):
            raise ValueError(
                "Invalid text option"
            )

        values[field] = value

    if (
        values["width_mm"] > flt(profile.max_width_mm)
        or values["height_mm"] > flt(profile.max_height_mm)
    ):
        raise ValueError(
            "Label exceeds printer dimensions"
        )

    return RasterOptions(
        dpi=cint(profile.dpi),
        margin_left_mm=flt(profile.margin_left_mm),
        margin_right_mm=flt(profile.margin_right_mm),
        margin_top_mm=flt(profile.margin_top_mm),
        margin_bottom_mm=flt(profile.margin_bottom_mm),
        **values,
    )


def prepare_entries(
    kind,
    selections,
    profile_name,
    layout_name,
    overrides,
    copies=1,
):
    require_user()
    validate_kind(kind)

    selections = parse(selections, list)
    overrides = parse(overrides or {}, dict)

    if not selections:
        raise ValueError("No labels selected")

    validate_copies(copies)

    if len(selections) * copies > MAX_LABELS:
        raise ValueError("Too many labels")

    profile = get_profile(profile_name)
    layout = get_layout(layout_name, kind)

    options = build_options(
        profile, layout, overrides
    )

    entries = []
    names = set()

    for selection in selections:
        if not isinstance(selection, dict):
            raise ValueError("Invalid label selection")

        if set(selection) - {
            "name", "barcode", "arrow_direction"
        }:
            raise ValueError(
                "Unknown label selection field"
            )

        name = selection.get("name")

        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name) > 140
        ):
            raise ValueError(
                "Invalid document name"
            )

        if name in names:
            raise ValueError(
                "Duplicate label selection"
            )

        names.add(name)

        if kind == "item":
            selected_barcode = selection.get(
                "barcode"
            )

            if (
                selected_barcode is not None
                and not isinstance(
                    selected_barcode, str
                )
            ):
                raise ValueError(
                    "Invalid barcode selection"
                )

            label = get_item_label(
                name, selected_barcode
            )

        else:
            label = get_warehouse_label(name)

        individual = options

        direction = selection.get(
            "arrow_direction"
        )

        if direction not in (None, "", "Shared"):
            individual = replace(
                options,
                arrow_direction=direction,
            )

        entries.append((label, individual))

    return profile, entries


@frappe.whitelist(methods=["POST"])
def preview(
    kind,
    selections,
    profile_name,
    layout_name,
    overrides=None,
):
    require_user()

    try:
        selections = parse(selections, list)

        if len(selections) != 1:
            raise ValueError(
                "Select exactly one preview label"
            )

        profile, entries = prepare_entries(
            kind,
            selections,
            profile_name,
            layout_name,
            overrides,
        )

        result = render_label(*entries[0])

        return {
            "image": b64encode(
                result.png()
            ).decode("ascii"),
            "geometry": result.geometry,
            "dpi": result.options.dpi,
            "width_mm": result.options.width_mm,
            "height_mm": result.options.height_mm,
        }

    except (ValueError, TypeError) as exc:
        frappe.throw(_(str(exc)))


@frappe.whitelist(methods=["POST"])
def generate(
    kind,
    selections,
    profile_name,
    layout_name,
    overrides=None,
    copies=1,
    output_format=None,
    paper="roll",
):
    require_user()

    try:
        if type(copies) is not int:
            if (
                isinstance(copies, str)
                and copies.isdecimal()
            ):
                copies = int(copies)
            else:
                raise ValueError(
                    "Invalid copy count"
                )

        profile, entries = prepare_entries(
            kind,
            selections,
            profile_name,
            layout_name,
            overrides,
            copies,
        )

        output_format = (
            output_format or profile.output_format
        )

        if output_format not in (
            "PDF", "PNG", "ZPL"
        ):
            raise ValueError(
                "Invalid output format"
            )

        if paper not in ("roll", "A4"):
            raise ValueError(
                "Invalid paper format"
            )

        if (
            output_format == "ZPL"
            and cint(profile.dpi) not in (
                203, 300, 600
            )
        ):
            raise ValueError(
                "Unsupported ZPL resolution"
            )

        # Bound total output work, including copies.
        pixels = sum(
            options.width_px * options.height_px
            for _, options in entries
        )

        if pixels * copies > 100_000_000:
            raise ValueError(
                "Print batch exceeds raster limit"
            )

        rendered = render_batch(
            entries, copies=copies
        )

        if output_format == "PDF":
            content = export_pdf(
                rendered,
                copies=copies,
                paper=paper,
            )

            extension = "pdf"
            mime = "application/pdf"

        elif output_format == "PNG":
            content, extension, mime = export_png(
                rendered,
                copies=copies,
            )

        else:
            content = export_zpl(
                rendered,
                copies=copies,
            )

            extension = "zpl"
            mime = "application/octet-stream"

        frappe.local.response.update({
            "filename": (
                f"{kind}-labels-"
                f"{profile.dpi}dpi.{extension}"
            ),
            "filecontent": content,
            "content_type": mime,
            "type": "download",
        })

    except (ValueError, TypeError) as exc:
        frappe.throw(_(str(exc)))
