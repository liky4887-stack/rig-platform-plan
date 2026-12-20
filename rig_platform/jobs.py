"""Scheduler jobs. Rule-based. They create Automation Report documents and Notification Log entries. They never submit a Daily Report and never
change a Copilot Proposal. Later AI monitoring plugs in through the hook rig_platform_rollup_observers (read-only copy of the summary)."""
import datetime as dt
import json
from pathlib import Path

import frappe

from rig_platform import data
from rig_platform.logic import billing as billing_logic
from rig_platform.logic import rollup


def _items():
    p = Path(frappe.get_app_path("rig_platform", "public", "data", "items.json"))
    return json.loads(p.read_text(encoding="utf-8"))["items"]


def _gather(kind, today):
    rigs = frappe.get_all("Rig", fields=["name", "current_status"], limit_page_length=0)
    reports = frappe.get_all("Daily Report", fields=["name", "rig", "report_date", "tour", "docstatus", "fingerprint"], limit_page_length=0)
    hours = frappe.get_all("Rig Hours Entry", fields=["rig", "rate_tier", "hours", "entry_date"], limit_page_length=0)
    proposals = frappe.get_all("Copilot Proposal", fields=["status"], limit_page_length=0)
    tiers = {t["name"]: t["rate"] for t in frappe.get_all("Rate Tier", fields=["name", "rate"], limit_page_length=0)}
    bill = billing_logic.summarize(hours, tiers)
    return rollup.build(kind, today, rigs, reports, hours, proposals, _items(), bill, spares=data.spares(), rules=data.maintenance_rules(), certs=data.certificates(), incidents=data.incidents(), repairs=data.repairs())


def _users_with(role):
    names = frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent", limit_page_length=0)
    return [u for u in set(names) if u not in ("Administrator", "Guest") and frappe.db.get_value("User", u, "enabled")]


def _notify(doc, summary):
    for role in (rollup.COMPANY_MAN, rollup.APPROVER):
        mine = rollup.recipients(summary["alerts"], role)
        if not mine:
            continue
        subject = f"تقرير آلي ({summary['kind']}): {len(mine)} تنبيه | Automation report: {len(mine)} alerts"
        for user in _users_with(role):
            frappe.get_doc({"doctype": "Notification Log", "for_user": user, "type": "Alert", "subject": subject, "document_type": "Automation Report", "document_name": doc.name}).insert(ignore_permissions=True)


def _email_pack(summary):
    """Weekly pack by email to the Rig Approver users. OFF unless the site config key rig_platform_email_pack is 1 (owner decision, OPEN).
    Needs an outgoing email account on the site; without one, Frappe leaves the mail in the Email Queue. A failure here never blocks the job."""
    if not frappe.conf.get("rig_platform_email_pack"):
        return
    try:
        from frappe.utils.pdf import get_pdf

        from rig_platform.logic import export

        names = _users_with(rollup.APPROVER)
        users = frappe.get_all("User", filters={"name": ["in", names]}, fields=["email", "enabled"], limit_page_length=0) if names else []
        to = export.pack_recipients(users)
        if not to:
            return
        frappe.sendmail(recipients=to, subject="الحزمة الأسبوعية | Weekly management pack", message=export.pack_html(summary), attachments=[{"fname": "weekly-pack.pdf", "fcontent": get_pdf(export.pack_html(summary))}])
    except Exception:
        frappe.log_error(title="rig_platform weekly pack email failed")


def _observers(summary):
    for path in frappe.get_hooks("rig_platform_rollup_observers") or []:
        try:
            frappe.get_attr(path)(json.loads(json.dumps(summary)))
        except Exception:
            frappe.log_error(title="rig_platform rollup observer failed", message=path)  # an observer never blocks the job


def generate(kind: str, today=None):
    today = today or frappe.utils.getdate(frappe.utils.nowdate())
    summary = _gather(kind, today)
    existing = frappe.db.get_value("Automation Report", {"report_type": kind, "period_end": summary["period_end"]}, "name")
    values = {"report_type": kind, "period_start": summary["period_start"], "period_end": summary["period_end"], "generated_on": frappe.utils.now_datetime(),
              "alert_count": len(summary["alerts"]), "headline": ", ".join(f"{a['code']}={a['count']}" for a in summary["alerts"]) or "no alerts", "summary": json.dumps(summary, ensure_ascii=False)}
    if existing:
        doc = frappe.get_doc("Automation Report", existing)
        doc.update(values)
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc({"doctype": "Automation Report", **values}).insert(ignore_permissions=True)
        _notify(doc, summary)
    if kind == "Weekly":
        _email_pack(summary)
    _observers(summary)
    return doc.name


def daily():
    generate("Daily")


def weekly():
    generate("Weekly")
