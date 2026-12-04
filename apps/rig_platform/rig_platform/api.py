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
