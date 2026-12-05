import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class LabelPrinterProfile(Document):
    def validate(self):
        if self.dpi not in ("180", "203", "300", "600"):
            frappe.throw(_("Invalid printer resolution"))

        width = flt(self.max_width_mm)
        height = flt(self.max_height_mm)

        if not 6 <= width <= 300:
            frappe.throw(_("Invalid printer width"))

        if not 3 <= height <= 300:
            frappe.throw(_("Invalid printer height"))

        margins = [
            flt(self.margin_left_mm),
            flt(self.margin_right_mm),
            flt(self.margin_top_mm),
            flt(self.margin_bottom_mm),
        ]

        if any(value < 0 for value in margins):
            frappe.throw(_("Invalid printer margins"))

        if (
            margins[0] + margins[1] >= width
            or margins[2] + margins[3] >= height
        ):
            frappe.throw(_("Printable area is empty"))

        if self.cups_queue and not re.fullmatch(
            r"[A-Za-z0-9_.-]{1,127}",
            self.cups_queue,
        ):
            frappe.throw(_("Invalid CUPS queue name"))

        if self.output_format == "ZPL" and self.dpi not in (
            "203", "300", "600"
        ):
            frappe.throw(_("Invalid ZPL printer resolution"))
