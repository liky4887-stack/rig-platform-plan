"""Read-only data for the web UI. Every query goes through frappe.get_list, so Frappe roles apply (review L111)."""
import frappe

from rig_platform.logic import status as status_logic

EXPECTED_RIGS = 12  # review L42


@frappe.whitelist()
def overview() -> dict:
    if frappe.session.user == "Guest":
        from rig_platform.logic.messages import translate

        frappe.throw(translate("Login required", getattr(frappe.local, "lang", "ar") or "ar"), frappe.PermissionError)
    rigs = frappe.get_list("Rig", fields=["name", "rig_name", "current_status", "is_pilot_rig"], limit_page_length=500, order_by="rig_name asc")
    reports = frappe.get_list(
        "Daily Report", fields=["name", "rig", "report_date", "tour", "docstatus", "fingerprint", "total_daywork"], limit_page_length=500, order_by="report_date desc"
    )
    proposals = frappe.get_list("Copilot Proposal", fields=["name", "requester", "status", "ai_drafted", "proposal_text"], limit_page_length=200, order_by="modified desc")
    fleet = status_logic.fleet_view({r["name"]: r["current_status"] for r in rigs if r.get("current_status")}, EXPECTED_RIGS)
    return {
        "user": frappe.session.user,
        "expected_rigs": EXPECTED_RIGS,
        "rigs": rigs,
        "fleet": fleet,
        "reports": reports,
        "proposals": proposals,
    }


@frappe.whitelist()
def rigs_tree() -> dict:
    """Standalone rigs dashboard from the owner's sketch (2026-12-03, received 2026-12-09): per rig, equipment
    (books = controlled documents, parts, PMs = maintenance rules), crew split on board / off rig, location,
    status, type and the maintenance/repair history. Read-only; the page groups the rows (public/js/model.js rigsTree)."""
    _login_required()
    rigs = frappe.get_list("Rig", fields=["name", "rig_name", "current_status", "rig_type", "location", "is_pilot_rig"], limit_page_length=500, order_by="rig_name asc")
    books = frappe.get_list("Controlled Document", fields=["name", "title", "doc_kind", "revision", "rig"], limit_page_length=0)
    parts = frappe.get_list("Spare Part", fields=["name", "part_code", "part_name", "rig", "on_hand", "reorder_level"], limit_page_length=0)
    pms = frappe.get_list("Maintenance Rule", fields=["name", "rig", "equipment", "interval_hours", "last_service_date"], limit_page_length=0)
    crew = frappe.get_list("Crew Member", fields=["name", "person_name", "position", "rig", "status"], limit_page_length=0, order_by="person_name asc")
    repairs = frappe.get_list("Repair Log", fields=["name", "rig", "equipment", "repair_date", "downtime_hours", "repair_cost", "part_code"], limit_page_length=0, order_by="repair_date desc")
    return {"rigs": rigs, "books": books, "parts": parts, "pms": pms, "crew": crew, "repairs": repairs}


@frappe.whitelist()
def receive_report(client_id: str, rig: str, report_date: str, tour: str, fields: str = "{}") -> dict:
    """Idempotent intake for a report made on a tablet (offline rules: logic/offline.py).
    stored: new draft report. duplicate: this client id was received before. conflict: another report already holds the same rig, date and tour.
    Needs create permission on Daily Report. Reports arrive as drafts; signing stays a separate online step (OPEN, review L59)."""
    import json

    if not client_id:
        from rig_platform.logic.messages import translate

        frappe.throw(translate("client_id is required", getattr(frappe.local, "lang", "ar") or "ar"))
    frappe.has_permission("Daily Report", "create", throw=True)
    existing = frappe.db.get_value("Daily Report", {"client_id": client_id}, "name")
    if existing:
        return {"status": "duplicate", "name": existing}
    clash = frappe.db.get_value("Daily Report", {"rig": rig, "report_date": report_date, "tour": tour, "docstatus": ["<", 2]}, "name")
    if clash:
        return {"status": "conflict", "name": clash}
    data = json.loads(fields or "{}")
    doc = frappe.get_doc({"doctype": "Daily Report", "rig": rig, "report_date": report_date, "tour": tour, "client_id": client_id, **data})
    doc.insert()
    return {"status": "stored", "name": doc.name}


@frappe.whitelist()
def billing_summary() -> dict:
    """Hours by rig and rate tier from Rig Hours Entry, priced only with rates the owner entered in Rate Tier (logic/billing.py)."""
    if frappe.session.user == "Guest":
        from rig_platform.logic.messages import translate

        frappe.throw(translate("Login required", getattr(frappe.local, "lang", "ar") or "ar"), frappe.PermissionError)
    from rig_platform.logic import billing

    entries = frappe.get_list("Rig Hours Entry", fields=["rig", "rate_tier", "hours"], limit_page_length=5000)
    tiers = {t["name"]: t["rate"] for t in frappe.get_list("Rate Tier", fields=["name", "rate"], limit_page_length=500)}
    out = billing.summarize(entries, tiers)
    out["tiers"] = [{"name": k, "rate": v or None} for k, v in sorted(tiers.items())]
    return out


def _roles():
    return set(frappe.get_roles())


@frappe.whitelist()
def automation_overview() -> dict:
    """Latest Daily and Weekly roll-up for the self-service page (read-only)."""
    import json

    _login_required()
    out = {"can_run": bool(_roles() & {"Rig Approver", "System Manager"})}
    for kind in ("Daily", "Weekly"):
        rows = frappe.get_list("Automation Report", filters={"report_type": kind}, fields=["name", "period_start", "period_end", "generated_on", "summary"], order_by="period_end desc", limit_page_length=1)
        out[kind.lower()] = None if not rows else {**rows[0], "summary": json.loads(rows[0]["summary"] or "{}")}
    return out


@frappe.whitelist()
def run_rollup(kind: str) -> dict:
    """Run a roll-up now. Approver or System Manager only. Same job as the scheduler; it prepares and flags, it does not sign or approve."""
    if kind not in ("Daily", "Weekly"):
        frappe.throw("kind must be Daily or Weekly")
    if not (_roles() & {"Rig Approver", "System Manager"}):
        frappe.throw("Not permitted", frappe.PermissionError)
    from rig_platform import jobs

    return {"name": jobs.generate(kind)}


def _login_required(allow_client: bool = False):
    """Login needed. A client-only user (Rig Client alone) is refused everywhere except where allow_client is set: the internal pages read with get_all,
    which ignores row permissions, so the guard must be here."""
    if frappe.session.user == "Guest":
        from rig_platform.logic.messages import translate

        frappe.throw(translate("Login required", getattr(frappe.local, "lang", "ar") or "ar"), frappe.PermissionError)
    if not allow_client:
        from rig_platform.logic import permissions

        if permissions.is_client_only(_roles()):
            frappe.throw("Not permitted", frappe.PermissionError)


@frappe.whitelist()
def npt_summary() -> dict:
    """Utilisation and NPT per rig and fleet from signed reports, using the owner's Code Class mapping (logic/npt.py)."""
    _login_required()
    from rig_platform import data
    from rig_platform.logic import npt

    mapping = data.code_map()
    out = npt.summarize(data.npt_inputs(), mapping)
    out["mapped_codes"] = len(mapping)
    return out


@frappe.whitelist()
def operations_overview() -> dict:
    """Spares, maintenance by running hours and crew certificates with their status as of today."""
    _login_required()
    from rig_platform import data
    from rig_platform.logic import hse, ops, repairs

    today = frappe.utils.getdate(frappe.utils.nowdate())
    reps = data.repairs()
    return {"as_of": str(today), "hse": hse.summarize(data.incidents(), today), "repeat_failures": repairs.repeat_failures(reps, today), "repair_costs": repairs.cost_per_rig(reps), "spares": ops.spare_status(data.spares()), "maintenance": ops.maintenance_status(data.maintenance_rules()), "certs": ops.cert_status(data.certificates(), today)}


def _selling_price_list(customer: str, company: str) -> dict:
    """Sales Invoice needs selling_price_list, price_list_currency and plc_conversion_rate (MandatoryError in the v39 real-site run).
    Order: the Customer's price list, its Customer Group's, then Selling Settings (same order as ERPNext's own sales_invoice.py lines 1129 to 1139, read).
    Only a price list in the Company currency is accepted; another currency needs an exchange-rate decision from the owner (OPEN), so it stops with a clear message."""
    cust_pl, group = frappe.db.get_value("Customer", customer, ["default_price_list", "customer_group"])
    name = cust_pl or frappe.db.get_value("Customer Group", group, "default_price_list") or frappe.db.get_single_value("Selling Settings", "selling_price_list")
    if not name:
        frappe.throw("No selling price list: set a default price list on the Customer, its Customer Group, or Selling Settings")
    pl_currency = frappe.db.get_value("Price List", name, "currency")
    if pl_currency != frappe.db.get_value("Company", company, "default_currency"):
        frappe.throw("Price list %s is in %s, not the Company currency. Choose a price list in the Company currency." % (name, pl_currency))
    return {"selling_price_list": name, "price_list_currency": pl_currency, "plc_conversion_rate": 1}


@frappe.whitelist()
def create_invoice_draft(customer: str, item_code: str, company: str) -> dict:
    """Draft ERPNext Sales Invoice from the billable-hours summary: one line per rig and rate tier that has a rate. Never submitted.
    Needs create permission on Sales Invoice (System Manager or an accounts role). Customer, item and company are the owner's data (OPEN)."""
    frappe.has_permission("Sales Invoice", "create", throw=True)
    from rig_platform.logic import invoice

    lines, skipped = invoice.build_lines(billing_summary()["rows"])
    if not lines:
        frappe.throw("No billing row has a rate yet")
    pl = _selling_price_list(customer, company)
    uom = frappe.db.get_value("Item", item_code, "stock_uom")  # Sales Invoice Item requires uom and conversion_factor (item json, read); stock UOM with factor 1 is the plain case
    doc = frappe.get_doc({"doctype": "Sales Invoice", "customer": customer, "company": company, **pl, "items": [{"item_code": item_code, "uom": uom, "conversion_factor": 1, **ln} for ln in lines]}).insert()
    return {"name": doc.name, "docstatus": doc.docstatus, "lines": len(lines), "skipped": skipped}


@frappe.whitelist()
def my_home() -> dict:
    """Landing page for the signed-in user by role (logic/permissions.home_page)."""
    _login_required(allow_client=True)
    from rig_platform.logic import permissions

    return {"home": permissions.home_page(_roles()), "can_import": "System Manager" in _roles(), "client_only": permissions.is_client_only(_roles())}


@frappe.whitelist()
def system_health() -> dict:
    """Read-only health checks (logic/health.py). A source that cannot be read gives 'unknown', never a guess."""
    _login_required()
    import glob
    import os
    import time

    from rig_platform.logic import health

    def age_h(kind):
        rows = frappe.get_all("Automation Report", filters={"report_type": kind}, fields=["generated_on"], order_by="generated_on desc", limit_page_length=1)
        return None if not rows else (frappe.utils.now_datetime() - frappe.utils.get_datetime(rows[0]["generated_on"])).total_seconds() / 3600

    backup = None
    try:
        files = glob.glob(os.path.join(frappe.get_site_path("private", "backups"), "*"))
        if files:
            backup = (time.time() - max(os.path.getmtime(f) for f in files)) / 3600
    except Exception:
        backup = None
    try:
        from frappe.utils.scheduler import is_scheduler_inactive

        inactive = bool(is_scheduler_inactive())
    except Exception:
        inactive = None
    tiers = frappe.get_all("Rate Tier", fields=["rate"], limit_page_length=0)
    since = frappe.utils.add_to_date(frappe.utils.now_datetime(), hours=-24)
    return {"checks": health.evaluate({
        "scheduler_inactive": inactive, "daily_age_h": age_h("Daily"), "weekly_age_h": age_h("Weekly"), "backup_age_h": backup,
        "rigs": frappe.db.count("Rig"), "expected_rigs": 12, "errors_24h": frappe.db.count("Error Log", {"creation": [">", since]}),
        "code_classes": frappe.db.count("Code Class"), "tiers_total": len(tiers), "tiers_without_rate": len([t for t in tiers if not t["rate"]]),
    }), "as_of": str(frappe.utils.now_datetime())[:19]}


IMPORTABLE = ("Rig", "Rate Tier", "Code Class", "Crew Certificate", "Spare Part")


@frappe.whitelist()
def import_csv(doctype: str, text: str, commit: int = 0) -> dict:
    """Check (commit=0) or insert (commit=1) a CSV. System Manager only. All or nothing: one bad or already existing row blocks the file.
    Rows are inserted with normal permission checks, as documents (so validations and hooks run). Nothing is updated or deleted."""
    if "System Manager" not in _roles():
        frappe.throw("Not permitted", frappe.PermissionError)
    if doctype not in IMPORTABLE:
        frappe.throw("doctype not importable")
    from rig_platform.logic import csv_import

    res = csv_import.parse(doctype, text)
    key = csv_import.KEY.get(doctype)
    if not res["errors"] and key:
        for n, row in enumerate(res["rows"], start=2):
            if frappe.db.exists(doctype, {key: row[key]}):
                res["errors"].append({"line": n, "code": "exists", "field": key})
    out = {"count": res["count"], "errors": res["errors"], "inserted": 0}
    if int(commit) and not res["errors"]:
        for row in res["rows"]:
            frappe.get_doc({"doctype": doctype, **row}).insert()
        out["inserted"] = len(res["rows"])
    return out


def _download(filename: str, content, mime: str):
    """Send a file as a browser download (Frappe 'download' response type)."""
    frappe.response["filename"] = filename
    frappe.response["filecontent"] = content.encode("utf-8") if isinstance(content, str) else content
    frappe.response["type"] = "download"
    frappe.response["content_type"] = mime


@frappe.whitelist()
def export_reports_csv():
    """All daily reports as CSV (any state; the State column says which). Read access rules apply through get_list."""
    _login_required()
    from rig_platform.logic import export

    cols = ["name", "rig", "report_date", "tour", "tour_start", "tour_end", "total_daywork", "docstatus", "signed_by", "fingerprint"]
    rows = frappe.get_list("Daily Report", fields=cols, order_by="report_date desc", limit_page_length=0)
    for r in rows:
        r["docstatus"] = {0: "Draft", 1: "Signed", 2: "Cancelled"}.get(r["docstatus"], r["docstatus"])
    _download("daily-reports.csv", export.to_csv(cols, rows), "text/csv; charset=utf-8")


@frappe.whitelist()
def export_ddr_xml(name):
    """One SIGNED daily report as a DRAFT DDR Plus style XML (logic/export.py says what is mapped and what is not validated)."""
    _login_required()
    from rig_platform.logic import export

    # no type annotation on purpose: Daily Report names are integers (autoincrement) and Frappe rejects an int for a str hint
    doc = frappe.get_doc("Daily Report", str(name))
    doc.check_permission("read")
    if doc.docstatus != 1:
        frappe.throw("Only a signed report can be exported")
    rep = {"report_date": str(doc.report_date), "tour": doc.tour, "rig": doc.rig, "activities": [{"start_time": str(a.start_time), "end_time": str(a.end_time), "operation_code": a.operation_code, "remarks": a.remarks} for a in doc.activities]}
    _download(f"ddr-{doc.name}.xml", export.ddr_xml(rep), "application/xml; charset=utf-8")


def _weekly_html():
    import json

    from rig_platform.logic import export

    rows = frappe.get_list("Automation Report", filters={"report_type": "Weekly"}, fields=["summary"], order_by="period_end desc", limit_page_length=1)
    if not rows:
        frappe.throw("No weekly roll-up exists yet. Run it from the automation page.")
    return export.pack_html(json.loads(rows[0]["summary"] or "{}"))


@frappe.whitelist()
def weekly_pack_pdf():
    """The latest weekly roll-up as an Arabic-first PDF (Frappe's PDF engine). Email delivery is OPEN and not built."""
    _login_required()
    from frappe.utils.pdf import get_pdf

    _download("weekly-pack.pdf", get_pdf(_weekly_html()), "application/pdf")


@frappe.whitelist()
def documents_overview() -> dict:
    """Controlled documents with status as of today. A client-only user gets only client-visible rows and no internal fields (logic/docs.py)."""
    _login_required(allow_client=True)
    from rig_platform.logic import docs, permissions

    client = permissions.is_client_only(_roles())
    today = frappe.utils.getdate(frappe.utils.nowdate())
    rows = frappe.get_list("Controlled Document", fields=["name", "title", "doc_kind", "revision", "valid_until", "rig", "document_file", "client_visible"], limit_page_length=0)
    return {"as_of": str(today), "client_only": client, "rows": docs.overview(rows, today, client)}


@frappe.whitelist()
def witsml_preview(text: str) -> dict:
    """Read-only summary of a WITSML log file. Company man or System Manager. Nothing is stored."""
    if not (_roles() & {"Rig Company Man", "System Manager"}):
        frappe.throw("Not permitted", frappe.PermissionError)
    from rig_platform.logic import witsml

    try:
        summary = witsml.summarize(text)
        mapping = {r["platform_field"]: r["mnemonic"] for r in frappe.get_all("WITSML Curve Map", fields=["platform_field", "mnemonic"], limit_page_length=0)}
        return {"ok": True, **summary, "mapped": witsml.apply_map(summary, mapping)}
    except witsml.WitsmlError as e:
        return {"ok": False, "error": str(e), "logs": []}


@frappe.whitelist()
def my_work() -> dict:
    """Short list for the signed-in user's role from a fresh roll-up calculation (not stored, not notified). Select only (logic/work.py)."""
    _login_required()
    from rig_platform import jobs
    from rig_platform.logic import work

    today = frappe.utils.getdate(frappe.utils.nowdate())
    return work.select(jobs._gather("Daily", today), _roles())


@frappe.whitelist()
def export_reports_xlsx():
    """All daily reports as an Excel file (stdlib writer, logic/xlsx.py)."""
    _login_required()
    from rig_platform.logic import xlsx

    cols = ["name", "rig", "report_date", "tour", "tour_start", "tour_end", "total_daywork", "docstatus", "signed_by", "fingerprint"]
    rows = frappe.get_list("Daily Report", fields=cols, order_by="report_date desc", limit_page_length=0)
    for r in rows:
        r["docstatus"] = {0: "Draft", 1: "Signed", 2: "Cancelled"}.get(r["docstatus"], r["docstatus"])
        for k in ("report_date", "tour_start", "tour_end", "name"):
            r[k] = str(r[k]) if r.get(k) is not None else None
    _download("daily-reports.xlsx", xlsx.build(cols, rows), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def _decodable_image(content: bytes) -> bool:
    """True only if PIL can fully decode the bytes (Frappe's own File insert does this, and raises OSError on a truncated file)."""
    import io

    try:
        from PIL import Image

        with Image.open(io.BytesIO(content)) as im:
            im.load()
        return True
    except Exception:
        return False


def _attach_photo(client_id: str, slot, content: bytes) -> dict:
    """Attach one compressed JPEG to the DRAFT report that arrived with this client id (logic/photos.py). Private file. Signed reports are never changed."""
    from rig_platform.logic import photos

    name = frappe.db.get_value("Daily Report", {"client_id": client_id}, "name")
    if not name:
        return {"status": "no_report"}  # the report has not arrived yet; the tablet keeps the photo and tries again
    doc = frappe.get_doc("Daily Report", name)
    doc.check_permission("write")
    if doc.docstatus != 0:
        return {"status": "locked"}
    existing = frappe.get_all("File", filters={"attached_to_doctype": "Daily Report", "attached_to_name": str(name)}, pluck="file_name", limit_page_length=0)
    verdict = photos.check(client_id, slot, content, existing)
    if verdict == "duplicate":
        return {"status": "duplicate"}
    if verdict != "ok":
        return {"status": "rejected", "reason": verdict}
    if not _decodable_image(content):
        return {"status": "rejected", "reason": "bad_image"}  # Frappe decodes images on insert and would raise; refuse cleanly instead
    frappe.get_doc({"doctype": "File", "file_name": photos.file_name(client_id, int(slot)), "attached_to_doctype": "Daily Report", "attached_to_name": str(name), "content": content, "is_private": 1}).insert()
    return {"status": "stored"}


@frappe.whitelist()
def attach_photo(client_id: str, slot: int = 0) -> dict:
    """Upload one photo (multipart field 'file'). Needs write permission on the draft report."""
    _login_required()
    f = frappe.request.files.get("file") if getattr(frappe, "request", None) else None
    if not f:
        frappe.throw("No file")
    return _attach_photo(client_id, slot, f.read(photos_limit() + 1))


def photos_limit() -> int:
    from rig_platform.logic import photos

    return photos.MAX_BYTES


@frappe.whitelist()
def quality_summary() -> dict:
    """Data-quality components per rig (logic/quality.py)."""
    _login_required()
    from rig_platform.logic import quality

    today = frappe.utils.getdate(frappe.utils.nowdate())
    rigs = frappe.get_all("Rig", fields=["name", "current_status"], limit_page_length=0)
    reps = frappe.get_all("Daily Report", fields=["rig", "report_date", "tour", "docstatus"], limit_page_length=0)
    return {"as_of": str(today), "window_days": quality.WINDOW_DAYS, "rigs": quality.per_rig(rigs, reps, today)}


@frappe.whitelist()
def change_log() -> dict:
    """Latest changes to tracked documents (field names only). Approver or System Manager."""
    if not (_roles() & {"Rig Approver", "System Manager"}):
        frappe.throw("Not permitted", frappe.PermissionError)
    from rig_platform.logic import audit

    mine = [d["name"] for d in frappe.get_all("DocType", filters={"module": "Rig Platform", "istable": 0, "track_changes": 1}, fields=["name"], limit_page_length=0)]
    rows = frappe.get_all("Version", filters={"ref_doctype": ["in", mine]}, fields=["creation", "owner", "ref_doctype", "docname", "data"], order_by="creation desc", limit_page_length=200) if mine else []
    return {"tracked": sorted(mine), "rows": audit.summarize(rows)}


@frappe.whitelist()
def report_photo_counts() -> dict:
    """Number of attached photos per Daily Report name (for the reports list)."""
    _login_required()
    rows = frappe.get_all("File", filters={"attached_to_doctype": "Daily Report", "file_name": ["like", "tab-%"]}, fields=["attached_to_name"], limit_page_length=0)
    out = {}
    for r in rows:
        out[str(r["attached_to_name"])] = out.get(str(r["attached_to_name"]), 0) + 1
    return out
