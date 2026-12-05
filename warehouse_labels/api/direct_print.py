"""Explicit, audited CUPS submission. No automatic retries."""
import re
import json
from uuid import UUID
from hashlib import sha256
from dataclasses import asdict
import subprocess
from ipaddress import ip_address
import frappe
from frappe import _
from frappe.utils import cint, flt
from warehouse_labels.api.printing import prepare_entries, require_user, parse
from warehouse_labels.services.configuration import get_settings
from warehouse_labels.rendering.output import render_batch, export_pdf
from warehouse_labels.rendering.calibration import calibrate


def authorize():
    require_user()
    if frappe.session.user != "Administrator" and "System Manager" not in frappe.get_roles():
        frappe.throw(_("Direct printing requires System Manager"), frappe.PermissionError)


def destination(server, queue):
    host = str(ip_address(server.host))
    if ":" in host or not 1 <= cint(server.port) <= 65535:
        raise ValueError("Use an IPv4 print server and valid port")
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,126}", queue or ""):
        raise ValueError("Invalid CUPS queue name")
    return f"{host}:{server.port}"


@frappe.whitelist(methods=["POST"])
def submit(kind, selections, profile_name, layout_name, overrides=None, copies=1, notes="", request_id=None):
    authorize()
    if isinstance(copies, str) and copies.isdecimal():
        copies = int(copies)
    if not isinstance(notes, str) or len(notes) > 2000:
        frappe.throw(_("Invalid print notes"))
    if not request_id:
        frappe.throw(_("Print request ID is required"))
    try:
        request_id = str(UUID(str(request_id)))
    except (ValueError, TypeError):
        frappe.throw(_("Invalid print request ID"))
    selections = parse(selections, list)
    overrides = parse(overrides or {}, dict)
    fingerprint = sha256(json.dumps(
        [kind, selections, profile_name, layout_name, overrides, copies, notes],
        sort_keys=True, ensure_ascii=False, allow_nan=False,
    ).encode()).hexdigest()

    def existing_request():
        rows = frappe.db.sql(
            "SELECT name, requested_by, request_fingerprint, job_state, cups_job_id "
            "FROM `tabLabel Print Job` WHERE request_id=%s FOR UPDATE",
            (request_id,), as_dict=True,
        )
        if not rows:
            return None
        row = rows[0]
        if row.requested_by != frappe.session.user or row.request_fingerprint != fingerprint:
            frappe.throw(_("Print request ID already used"), frappe.PermissionError)
        return dict(job=row.name, state=row.job_state, cups_job_id=row.cups_job_id, duplicate=True)

    # Nonlocking fast path; unique index arbitrates concurrent inserts.
    if frappe.db.exists("Label Print Job", {"request_id": request_id}):
        return existing_request()
    if not get_settings().enable_direct_print:
        frappe.throw(_("Direct printing is disabled"))
    profile, entries = prepare_entries(kind, selections, profile_name, layout_name, overrides, copies)
    if not (profile.direct_print_enabled and profile.calibrated and profile.print_server):
        frappe.throw(_("Printer is not enabled and calibrated for direct printing"))
    server = frappe.get_doc("Label Print Server", profile.print_server)
    server.check_permission("read")
    if not server.enabled:
        frappe.throw(_("Print server is disabled"))
    address = destination(server, profile.cups_queue)
    if sum(o.width_px * o.height_px for _, o in entries) * copies > 100_000_000:
        frappe.throw(_("Print batch exceeds raster limit"))
    if profile.print_transport == "Brother Tape PDF":
        if any(
            abs(float(o.height_mm) - float(profile.max_height_mm)) > 0.001
            for _, o in entries
        ):
            frappe.throw(_("Label height must match calibrated tape width"))

    rendered = [calibrate(label, cint(profile.print_rotation), flt(profile.offset_x_mm), flt(profile.offset_y_mm)) for label in render_batch(entries, copies)]
    options = rendered[0].options
    if profile.print_transport != "Brother Tape PDF" or profile.medium != "Tape" or options.dpi != 180:
        frappe.throw(_("Only calibrated Brother tape PDF direct printing is currently supported"))
    if options.width_mm < 12.7 or options.height_mm < 12.7:
        frappe.throw(_("Custom media is below the supported driver dimensions"))
    content = export_pdf(rendered, copies=copies, paper="roll")
    snapshot = json.dumps({
        "kind": kind, "layout": layout_name, "copies": copies,
        "calibration": {"rotation": cint(profile.print_rotation), "x_mm": flt(profile.offset_x_mm), "y_mm": flt(profile.offset_y_mm)},
        "labels": [{"reference": selection["name"], "label": asdict(label), "options": asdict(option)}
                   for selection, (label, option) in zip(selections, entries)],
        "pdf_sha256": sha256(content).hexdigest(),
    }, ensure_ascii=False, indent=2)
    frappe.db.savepoint("wl_request")
    try:
        job = frappe.get_doc(dict(doctype="Label Print Job", request_id=request_id, request_fingerprint=fingerprint, label_kind=kind, layout_used=layout_name, print_snapshot=snapshot, printer_profile=profile.name, print_server=server.name, submitted_host=str(server.host), submitted_port=cint(server.port), queue_name=profile.cups_queue, requested_by=frappe.session.user, job_state="Submitting", label_count=len(entries)*copies, notes=notes)).insert(ignore_permissions=True)
    except (frappe.DuplicateEntryError, frappe.UniqueValidationError):
        # Restart the transaction after a concurrent insert.
        # A savepoint rollback retains the stale snapshot.
        frappe.db.rollback()
        existing = existing_request()
        if existing is None:
            raise
        return existing

    # Persist intent before the external side effect. A crash must not trigger retry.
    frappe.db.commit()
    args = ["/usr/bin/lp", "-h", address, "-d", profile.cups_queue, "-n", "1", "-t", "Warehouse Labels " + job.name]
    for option in (f"media=Custom.{options.width_mm:g}x{options.height_mm:g}mm", "print-scaling=none", "AutoCut=True", "AutoEject=True", "RequireMatchingLabelSize=True", "MirrorPrint=False", "ExtraMargin=0mm", "job-sheets=none,none"):
        args.extend(["-o", option])
    state, job_id, diagnostic = "Unknown", "", ""
    try:
        result = subprocess.run(args + ["-"], input=content, capture_output=True, timeout=30, check=False, env={"PATH":"/usr/bin:/bin", "LC_ALL":"C"})
        output = result.stdout.decode("utf-8", "replace")
        match = re.search(r"request id is (" + re.escape(profile.cups_queue) + r"-[0-9]+)", output)
        if result.returncode == 0 and match:
            state, job_id = "Accepted", match.group(1)
        else:
            diagnostic = (output + result.stderr.decode("utf-8", "replace"))[:2000]
    except (OSError, subprocess.TimeoutExpired) as exc:
        diagnostic = type(exc).__name__
    job.db_set(dict(job_state=state, cups_job_id=job_id, diagnostic=diagnostic), update_modified=True)
    frappe.db.commit()
    return dict(job=job.name, state=state, cups_job_id=job_id)


IPP_STATES = {
    "3": "Pending",
    "pending": "Pending",
    "4": "Held",
    "pending-held": "Held",
    "5": "Processing",
    "processing": "Processing",
    "6": "Stopped",
    "processing-stopped": "Stopped",
    "7": "Canceled",
    "canceled": "Canceled",
    "8": "Aborted",
    "aborted": "Aborted",
    "9": "Completed",
    "completed": "Completed",
}

TERMINAL_STATES = {
    "Completed", "Canceled", "Aborted"
}

IPP_JOB_TEST = """
{
    NAME "Warehouse Labels Get Job Attributes"
    OPERATION Get-Job-Attributes

    GROUP operation-attributes-tag
    ATTR charset attributes-charset utf-8
    ATTR language attributes-natural-language en
    ATTR uri job-uri $uri
    ATTR keyword requested-attributes job-id,job-printer-uri,job-state,job-state-reasons,job-state-message,job-impressions-completed,job-media-sheets-completed

    STATUS successful-ok
    EXPECT job-id OF-TYPE integer
    EXPECT job-state OF-TYPE enum
}
"""


def parse_ipp_job_status(output, job_id, queue):
    from urllib.parse import urlsplit, unquote

    # Ignore the outgoing request and parse only the response.
    if "RECEIVED:" not in output:
        raise ValueError("Missing IPP response")

    response = output.split("RECEIVED:", 1)[1]

    attributes = {}

    for line in response.splitlines():
        match = re.match(
            r"^\s*([a-z][a-z0-9-]*)\s+\([^)]+\)\s*=\s*(.*)$",
            line,
        )

        if match:
            attributes[match.group(1)] = match.group(2).strip()

    if attributes.get("job-id") != str(job_id):
        raise ValueError("IPP job identifier mismatch")

    printer_uri = attributes.get("job-printer-uri", "")

    printer_path = unquote(
        urlsplit(printer_uri).path
    )

    if printer_path != "/printers/" + queue:
        raise ValueError("IPP printer queue mismatch")

    raw_state = attributes.get("job-state", "")

    state = IPP_STATES.get(raw_state.lower())

    if not state:
        raise ValueError("Unknown IPP job state")

    def optional_count(key):
        value = attributes.get(key, "")

        if not value.isdecimal():
            return None

        return int(value)

    return {
        "state": state,
        "reasons": attributes.get(
            "job-state-reasons", ""
        )[:2000],
        "message": attributes.get(
            "job-state-message", ""
        )[:2000],
        "impressions": optional_count(
            "job-impressions-completed"
        ),
        "sheets": optional_count(
            "job-media-sheets-completed"
        ),
    }


def query_ipp_job(server, queue, cups_job_id):
    from tempfile import TemporaryDirectory
    from pathlib import Path

    address = destination(server, queue)

    match = re.fullmatch(
        re.escape(queue) + r"-([1-9][0-9]{0,9})",
        cups_job_id or "",
    )

    if not match:
        raise ValueError("Invalid CUPS job identifier")

    job_id = int(match.group(1))

    if job_id > 2147483647:
        raise ValueError("CUPS job identifier out of range")

    uri = f"ipp://{address}/jobs/{job_id}"

    with TemporaryDirectory(
        prefix="warehouse-labels-ipp-"
    ) as directory:

        testfile = Path(directory) / "job.test"
        testfile.write_text(IPP_JOB_TEST)

        result = subprocess.run(
            [
                "/usr/bin/ipptool",
                "-tv",
                uri,
                str(testfile),
            ],
            capture_output=True,
            timeout=10,
            check=False,
            env={
                "PATH": "/usr/bin:/bin",
                "LC_ALL": "C",
            },
        )

    output = result.stdout.decode(
        "utf-8", "replace"
    )

    if result.returncode != 0:
        diagnostic = (
            output
            + result.stderr.decode("utf-8", "replace")
        )

        raise ValueError(
            "IPP query failed: " + diagnostic[-1500:]
        )

    return parse_ipp_job_status(
        output,
        job_id,
        queue,
    )


@frappe.whitelist(methods=["POST"])
def refresh_status(job_name):
    from frappe.utils import now_datetime

    authorize()

    job = frappe.get_doc(
        "Label Print Job", job_name
    )

    job.check_permission("read")

    if job.job_state in TERMINAL_STATES:
        return dict(
            state=job.job_state,
            reasons=job.ipp_state_reasons or "",
        )

    if not job.cups_job_id:
        return dict(state=job.job_state)

    server = frappe.get_doc(
        "Label Print Server",
        job.print_server,
    )

    server.check_permission("read")

    if not server.enabled:
        frappe.throw(_("Print server is disabled"))

    values = {
        "last_status_check": now_datetime(),
    }

    try:
        if not job.submitted_host or not job.submitted_port:
            raise ValueError(
                "Original print server address unavailable"
            )

        if (
            str(server.host) != job.submitted_host
            or cint(server.port) != cint(job.submitted_port)
        ):
            raise ValueError(
                "Print server address changed since submission"
            )

        result = query_ipp_job(
            server,
            job.queue_name,
            job.cups_job_id,
        )

        values.update({
            "job_state": result["state"],
            "ipp_state_reasons": result["reasons"],
            "ipp_state_message": result["message"],
            "status_diagnostic": "",
        })

        if result["impressions"] is not None:
            values["impressions_completed"] = result["impressions"]

        if result["sheets"] is not None:
            values["media_sheets_completed"] = result["sheets"]

    except (
        ValueError,
        OSError,
        subprocess.TimeoutExpired,
    ) as exc:

        values.update({
            "job_state": "Unknown",
            "status_diagnostic": (
                type(exc).__name__ + ": " + str(exc)
            )[:2000],
        })

    # Prevent a concurrent refresh from overwriting a
    # terminal state with an older response.
    current = frappe.db.sql(
        """
        SELECT job_state
        FROM `tabLabel Print Job`
        WHERE name = %s
        FOR UPDATE
        """,
        (job.name,),
    )

    if not current:
        frappe.throw(_("Print job no longer exists"))

    if current[0][0] in TERMINAL_STATES:
        return dict(state=current[0][0])

    job.db_set(values, update_modified=True)

    return dict(
        state=values["job_state"],
        reasons=values.get("ipp_state_reasons", ""),
        message=values.get("ipp_state_message", ""),
        diagnostic=values.get("status_diagnostic", ""),
    )
