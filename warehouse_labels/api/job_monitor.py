"""Refresh print status without submitting print jobs."""

import frappe

from warehouse_labels.api.direct_print import (
    authorize,
    refresh_status,
)


def refresh_open_jobs():
    original_user = frappe.session.user

    report = {
        "checked": 0,
        "states": {},
        "errors": [],
    }

    try:
        frappe.set_user("Administrator")

        jobs = frappe.get_all(
            "Label Print Job",
            filters={
                "job_state": [
                    "in",
                    [
                        "Accepted",
                        "Unknown",
                        "Pending",
                        "Held",
                        "Processing",
                        "Stopped",
                    ],
                ],
                "cups_job_id": ["!=", ""],
            },
            fields=["name"],
            order_by="last_status_check asc, creation asc",
            limit_page_length=10,
        )

        for job in jobs:
            try:
                result = refresh_status(
                    job_name=job.name
                )

                state = result.get(
                    "state", "Unknown"
                )

                frappe.db.commit()

                report["checked"] += 1

                report["states"][state] = (
                    report["states"].get(state, 0) + 1
                )

            except Exception:
                frappe.db.rollback()

                report["errors"].append(job.name)

                frappe.log_error(
                    title="Warehouse Labels status refresh",
                    message=frappe.get_traceback(),
                )

    finally:
        frappe.set_user(original_user)

    return report


@frappe.whitelist(methods=["POST"])
def refresh_now():
    authorize()

    return refresh_open_jobs()
