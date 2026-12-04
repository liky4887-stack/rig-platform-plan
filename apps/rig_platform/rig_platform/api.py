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
