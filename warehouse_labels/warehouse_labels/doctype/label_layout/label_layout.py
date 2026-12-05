import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class LabelLayout(Document):
    def validate(self):
        width = flt(self.width_mm)
        height = flt(self.height_mm)

        if not 6 <= width <= 300:
            frappe.throw(_("Invalid label width"))

        if not 3 <= height <= 300:
            frappe.throw(_("Invalid label height"))

        for name in (
            "title_font_pt",
            "description_font_pt",
            "code_font_pt",
        ):
            if not 4 <= flt(self.get(name)) <= 72:
                frappe.throw(_("Invalid label font size"))

        if not 1 <= flt(self.arrow_size_mm) <= 100:
            frappe.throw(_("Invalid arrow size"))

        if (
            self.symbology == "None"
            and not self.show_title
            and not self.show_description
            and not self.show_code
            and self.arrow_direction == "None"
        ):
            frappe.throw(_("Label has no content"))

        if self.printer_profile:
            profile = frappe.get_doc(
                "Label Printer Profile",
                self.printer_profile,
            )

            if not profile.enabled:
                frappe.throw(_("Printer profile is disabled"))

            if (
                width > flt(profile.max_width_mm)
                or height > flt(profile.max_height_mm)
            ):
                frappe.throw(_("Label exceeds printer dimensions"))

            if (
                width <= (
                    flt(profile.margin_left_mm)
                    + flt(profile.margin_right_mm)
                )
                or height <= (
                    flt(profile.margin_top_mm)
                    + flt(profile.margin_bottom_mm)
                )
            ):
                frappe.throw(_("Printable area is empty"))
