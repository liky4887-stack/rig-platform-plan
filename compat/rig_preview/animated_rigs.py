"""Native, read-only data and guarded private media for the animated Rig Platform view."""
from base64 import b64encode
from collections import Counter
import json
from pathlib import Path
import re

import frappe


RIG_ROLES = {"Rig Company Man", "Rig Approver", "Rig Viewer", "System Manager"}
MEDIA_NAME = re.compile(r"(?:first\.webp|terminal\.png|single-rig\.webp|rig-(?:landscape|portrait)\.webp|[vh]-(?:first|last)\.webp|[vh](?:0\d|1\d)\.webp|wide(?:0\d|1\d|2[0-5])\.webp|scroll(?:0\d|1[0-8])\.webp|(?:[01]\d\d|2[0-3]\d|24[0-8])\.webp)\Z")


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
    result = _list("Rig", fields=["name", "rig_name", "current_status", "rig_type", "location"], order_by="rig_name asc", maximum=100)
    result["slots"] = _approved_slots(frappe.conf.get("rig_preview_slots"), result["rows"])
    return result


def _approved_slots(mapping, rows):
    if not isinstance(mapping, dict):
        return {}
    permitted = {r["name"] for r in rows}
    slots = {k: v for k, v in mapping.items() if k in {str(i) for i in range(1, 13)}
             and isinstance(v, str) and v in permitted}
    counts = Counter(slots.values())
    return {k: v for k, v in slots.items() if counts[v] == 1}


@frappe.whitelist(methods=["GET"])
def record(rig: str):
    _guard()
    if not isinstance(rig, str) or not rig or len(rig) > 140:
        frappe.throw("Invalid rig", frappe.ValidationError)
    # List queries and document permission both enforce the user's access; never fall back to get_all.
    rig_row = _list("Rig", filters={"name": rig}, fields=["name", "rig_name", "current_status", "rig_type", "location"], maximum=1)
    if not rig_row["rows"]:
        frappe.throw("Rig not available", frappe.PermissionError)
    frappe.get_doc("Rig", rig).check_permission("read")
    filters = {"rig": rig}
    crew = _list("Crew Member", filters=filters, fields=["name", "person_name", "position", "status"], order_by="person_name asc")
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
    daily = _list("Daily Report", filters=filters, fields=["name", "report_date", "report_number", "tour", "docstatus"],
                  order_by="report_date desc", maximum=50)
    linked_assets = sorted({row["asset"] for result in (rules, movements) for row in result["rows"] if row.get("asset")})
    assets = (_list("Asset", filters={"name": ["in", linked_assets]}, fields=["name", "asset_name"],
                    order_by="asset_name asc", maximum=100) if linked_assets else
              {"status": "available" if _row_access("Asset") else "restricted", "rows": [], "more": False})
    return {"rig": rig_row["rows"][0], "documents": books, "spares": parts, "maintenance": rules,
            "movements": movements, "daily": daily, "crew": crew, "assets": assets, "vehicles": _vehicles_for_rig(rig)}


def _vehicles_for_rig(rig):
    # Do not infer a physical vehicle assignment from a location, company, or shot.
    fields = [f.fieldname for f in frappe.get_meta("Vehicle").fields
              if f.fieldtype == "Link" and f.options == "Rig"] if frappe.db.exists("DocType", "Vehicle") else []
    if len(fields) != 1:
        return {"status": "unlinked", "rows": [], "more": False}
    return _list("Vehicle", filters={fields[0]: rig}, fields=["name", "make", "model"], order_by="name asc", maximum=50)


def _media_root():
    return Path(frappe.get_site_path("private", "rig_animated_media")).resolve()


def media_ready():
    _guard()
    root = _media_root()
    return all((root / name).is_file() for name in ["first.webp", "terminal.png", *(f"scroll{i:02}.webp" for i in range(19))])


def enhanced_landscape_ready():
    _guard()
    root = _media_root()
    return all((root / f"wide{i:02d}.webp").is_file() for i in range(26))


SOURCE_PACK_COUNT = {"portrait": ("sp", 17), "landscape": ("sw", 22)}
SOURCE_PACK_NAME = re.compile(r"(?:sp(?:0[0-9]|1[0-6])|sw(?:0[0-9]|1[0-9]|2[01]))\.pack\Z")


def _source_pack(name):
    if not isinstance(name, str) or not SOURCE_PACK_NAME.fullmatch(name):
        return None
    root = _media_root()
    pack = root / name
    if pack.is_symlink() or not pack.is_file() or not 24 < pack.stat().st_size <= 3_500_000:
        return None
    return pack


def source_tracks():
    _guard()
    return {kind: all(_source_pack(f"{prefix}{k:02}.pack") is not None for k in range(count))
            for kind, (prefix, count) in SOURCE_PACK_COUNT.items()}


@frappe.whitelist(methods=["GET"])
def source_pack(name: str):
    _guard()
    pack = _source_pack(name)
    if pack is None:
        frappe.throw("Frame pack not found", frappe.DoesNotExistError)
    from frappe.utils.response import as_raw
    frappe.local.response.update({
        "filename": name, "filecontent": pack.read_bytes(), "type": "download",
        "display_content_as": "inline", "content_type": "application/octet-stream",
    })
    response = as_raw()
    response.headers.update({"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
                             "Cross-Origin-Resource-Policy": "same-origin"})
    return response


def loading_brand():
    _guard()
    return _brand_image()


def _brand_image():
    logo = _media_root() / "faiad-loading-mark.webp"
    if logo.is_symlink() or not logo.is_file() or logo.stat().st_size > 85_000:
        return None
    value = logo.read_bytes()
    if value[:4] != b"RIFF" or value[8:12] != b"WEBP":
        return None
    return "data:image/webp;base64," + b64encode(value).decode("ascii")


def portrait_track():
    _guard()
    root = _media_root()
    manifest = root / "v-track.json"
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size > 10_000:
        return None
    try:
        raw = json.loads(manifest.read_text(encoding="utf-8"))
        end, starts, samples = raw["terminal"], raw["starts"], raw["samples"]
        if (raw.get("version") != 1 or type(end) is not int or not 5 < end < 10000 or
                not isinstance(starts, list) or not isinstance(samples, list) or
                len(starts) != 5 or not 1 <= len(samples) <= 200 or
                any(type(n) is not int for n in starts + samples) or
                starts != sorted(set(starts)) or samples != sorted(set(samples)) or
                starts[0] != 0 or starts[-1] >= end or samples[0] <= 0 or samples[-1] >= end or
                not set(starts[1:]).issubset(samples)):
            return None
    except (OSError, UnicodeError, ValueError, TypeError, KeyError):
        return None
    names = ["v-first.webp", "v-last.webp", *(f"v{i:02}.webp" for i in range((len(samples)+9)//10))]
    if any(not (root / name).is_file() or (root / name).is_symlink() for name in names):
        return None
    names = [path.replace('v','h',1) for path in names]
    enhanced = all((root / name).is_file() and not (root / name).is_symlink() for name in names)
    return {"version": 1, "terminal": end, "starts": starts, "samples": samples, "enhanced": enhanced}


@frappe.whitelist(methods=["GET"])
def frame(name: str):
    _guard()
    return _read_frame(name)


def _read_frame(name):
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


@frappe.whitelist(methods=['GET'])
def operations_frame(name: str):
    if name not in ('rig-landscape.webp', 'rig-portrait.webp'):
        frappe.throw('Frame not found', frappe.DoesNotExistError)
    from rig_platform.operations_api import workspace
    if frappe.conf.get('rig_animated_preview') is not True or not any(r['slot'] for r in workspace()['locations']):
        frappe.throw('Not permitted', frappe.PermissionError)
    return _read_frame(name)
