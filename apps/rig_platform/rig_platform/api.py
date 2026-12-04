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

    if frappe.session.user == "Guest":
        from rig_platform.logic.messages import translate

        frappe.throw(translate("Login required", getattr(frappe.local, "lang", "ar") or "ar"), frappe.PermissionError)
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


def _login_required():
    if frappe.session.user == "Guest":
        from rig_platform.logic.messages import translate

        frappe.throw(translate("Login required", getattr(frappe.local, "lang", "ar") or "ar"), frappe.PermissionError)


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
    from rig_platform.logic import ops

    today = frappe.utils.getdate(frappe.utils.nowdate())
    return {"as_of": str(today), "spares": ops.spare_status(data.spares()), "maintenance": ops.maintenance_status(data.maintenance_rules()), "certs": ops.cert_status(data.certificates(), today)}
