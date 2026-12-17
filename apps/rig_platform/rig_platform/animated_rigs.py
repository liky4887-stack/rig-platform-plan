"""Native, read-only data and guarded private media for the animated Rig Platform view."""
from pathlib import Path
import re

import frappe


RIG_ROLES = {"Rig Company Man", "Rig Approver", "Rig Viewer", "System Manager"}
MEDIA_NAME = re.compile(r"(?:first\.webp|terminal\.png|(?:[01]\d\d|2[0-3]\d|24[0-8])\.webp)\Z")


def permitted():
    return frappe.session.user != "Guest" and bool(RIG_ROLES.intersection(frappe.get_roles()))


def _guard():
    frappe.local.response_headers["Cache-Control"] = "private, no-store"
    if frappe.conf.get("rig_animated_preview") is not True or not permitted():
        frappe.throw("Not permitted", frappe.PermissionError)


def _row_access(doctype):
    return frappe.has_permission(doctype, "read")


def _list(doctype, *, filters=None, fields, order_by=None, maximum=100):
    if not _row_access(doctype):
        return {"status": "restricted", "rows": [], "more": False}
    rows = frappe.get_list(doctype, filters=filters, fields=fields, order_by=order_by, limit_page_length=maximum + 1)
    return {"status": "available", "rows": rows[:maximum], "more": len(rows) > maximum}


@frappe.whitelist(methods=["GET"])
def fleet():
    _guard()
    return _list("Rig", fields=["name", "rig_name", "current_status", "rig_type", "location"], order_by="rig_name asc", maximum=100)


@frappe.whitelist(methods=["GET"])
def record(rig: str):
    _guard()
    if not isinstance(rig, str) or not rig or len(rig) > 140:
        frappe.throw("Invalid rig", frappe.ValidationError)
    # List queries and document permission both enforce the user's access; never fall back to get_all.
    rig_row = _list("Rig", filters={"name": rig}, fields=["name", "rig_name"], maximum=1)
    if not rig_row["rows"]:
        frappe.throw("Rig not available", frappe.PermissionError)
    frappe.get_doc("Rig", rig).check_permission("read")
    filters = {"rig": rig}
    books = _list("Controlled Document", filters=filters, fields=["name", "title", "doc_kind", "revision"], order_by="title asc")
    parts = _list("Spare Part", filters=filters, fields=["name", "part_code", "part_name", "on_hand", "item_code"], order_by="part_code asc")
    for row in parts["rows"]:
        # An Item-linked spare's legacy count is not ERPNext stock. Do not use an unscoped Bin sum.
        if row.get("item_code"):
            row["on_hand"] = None
            row["quantity_source"] = "linked_item_unverified"
        else:
            row["quantity_source"] = "rig_spare_record"
    rules = _list("Maintenance Rule", filters=filters, fields=["name", "equipment", "interval_hours", "last_service_date", "asset"], order_by="equipment asc")
    movements = _list("Rig Maintenance Order", filters=filters,
                      fields=["name", "asset", "item", "quantity", "stock_uom", "docstatus"], order_by="creation desc", maximum=50)
    return {"rig": rig_row["rows"][0], "documents": books, "spares": parts, "maintenance": rules, "movements": movements}


def _media_root():
    return Path(frappe.get_site_path("private", "rig_animated_media")).resolve()


def media_ready():
    _guard()
    root = _media_root()
    return all((root / name).is_file() for name in ["first.webp", "terminal.png", *(f"{i:03}.webp" for i in range(249))])


@frappe.whitelist(methods=["GET"])
def frame(name: str):
    _guard()
    if not isinstance(name, str) or not MEDIA_NAME.fullmatch(name):
        frappe.throw("Frame not found", frappe.DoesNotExistError)
    root = _media_root()
    file = (root / name).resolve()
    if file.parent != root or not file.is_file() or file.stat().st_size > 5_000_000:
        frappe.throw("Frame not found", frappe.DoesNotExistError)
    frappe.local.response.update({
        "filename": name, "filecontent": file.read_bytes(), "type": "download", "display_content_as": "inline",
        "content_type": "image/png" if name.endswith(".png") else "image/webp",
    })
    # Use the supported raw response wrapper and prevent intermediary caching of authorized content.
    from frappe.utils.response import as_raw
    response = as_raw()
    response.headers.update({"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Cross-Origin-Resource-Policy": "same-origin"})
    return response
