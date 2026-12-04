"""Rule-based roll-up for the scheduler jobs. Pure functions, no Frappe. It prepares, flags and summarizes. It never signs a report and never
approves a proposal, decision or action: those stay human (review L49, L59, L112). No AI here. Observers can be hooked in later (jobs.py).

Sources: hours by rig and tier L125; one report per rig, date and tour (three tours, L59 model, INFERENCE for the expected count);
D-items and actions from the tracker file (status as written in the review, not live); R1 gate wording L153.
Alert thresholds below are my choice, not the review's: DRAFT_ALERT_DAYS."""
from __future__ import annotations

import datetime as dt

from . import hse as hse_logic
from . import ops
from . import repairs as repairs_logic

TOURS = ("Tour 1", "Tour 2", "Tour 3")
DRAFT_ALERT_DAYS = 2  # INFERENCE: a draft older than this many days is flagged
CLOSED = ("Approved", "Done", "Closed", "Deferred on purpose")  # mirrors model.js
BOUNDARY = "Automation prepares, flags and summarizes. It never signs a report and never approves a proposal, decision or action."
COMPANY_MAN, APPROVER = "Rig Company Man", "Rig Approver"


def _d(v) -> dt.date:
    return v if isinstance(v, dt.date) and not isinstance(v, dt.datetime) else dt.date.fromisoformat(str(v)[:10])


def period(kind: str, today: dt.date):
    end = today - dt.timedelta(days=1)
    return (end, end) if kind == "Daily" else (end - dt.timedelta(days=6), end)


def build(kind: str, today, rigs, reports, hours, proposals, items, billing, expected_rigs: int = 12, spares=None, rules=None, certs=None, incidents=None, repairs=None) -> dict:
    today = _d(today)
    start, end = period(kind, today)
    days = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
    status_mix = {}
    for r in rigs:
        s = r.get("current_status") or "none"
        status_mix[s] = status_mix.get(s, 0) + 1
    operating = sorted(r["name"] for r in rigs if r.get("current_status") == "Operating")
    live = {(x["rig"], str(_d(x["report_date"])), x["tour"]) for x in reports if x.get("docstatus", 0) < 2}
    missing = [{"rig": rig, "date": str(day), "tour": tour} for rig in operating for day in days for tour in TOURS if (rig, str(day), tour) not in live]
    hours_per_rig = {}
    for h in hours:
        if start <= _d(h["entry_date"]) <= end:
            hours_per_rig[h["rig"]] = round(hours_per_rig.get(h["rig"], 0.0) + float(h["hours"] or 0), 2)
    drafts = sorted(({"name": x.get("name"), "rig": x["rig"], "date": str(_d(x["report_date"])), "tour": x["tour"], "age_days": (today - _d(x["report_date"])).days} for x in reports if x.get("docstatus") == 0), key=lambda d: -d["age_days"])
    aging = {"0-1": 0, "2-3": 0, "4+": 0}
    for d in drafts:
        aging["0-1" if d["age_days"] <= 1 else "2-3" if d["age_days"] <= 3 else "4+"] += 1
    stale = [d for d in drafts if d["age_days"] >= DRAFT_ALERT_DAYS]
    pending = sum(1 for p in proposals if p.get("status") == "Pending")
    overdue = [{"id": i["id"], "kind": i["kind"], "title": i["title"], "due": i["due"], "who": i["who"]} for i in items if i.get("status") not in CLOSED and i.get("due") and _d(i["due"]) < today]
    fp_bad = [x.get("name") for x in reports if x.get("docstatus") == 1 and len(x.get("fingerprint") or "") != 12]
    non_op = sorted({h["rig"] for h in hours if start <= _d(h["entry_date"]) <= end and h["rig"] not in operating})
    alerts = []

    def alert(code, sev, count, roles):
        if count:
            alerts.append({"code": code, "severity": sev, "count": count, "roles": list(roles)})

    alert("missing_reports", "high", len(missing), (COMPANY_MAN, APPROVER))
    alert("draft_aging", "medium", len(stale), (COMPANY_MAN, APPROVER))
    alert("proposals_pending", "info", pending, (APPROVER,))
    alert("items_overdue", "high", len(overdue), (APPROVER,))
    alert("billing_unpriced", "medium", billing.get("rows_without_rate", 0), (APPROVER,))
    low = [x for x in ops.spare_status(spares or []) if x["low"]]
    due = [x for x in ops.maintenance_status(rules or []) if x["status"] == "due"]
    cs = ops.cert_status(certs or [], today)
    expired, expiring = [c for c in cs if c["status"] == "expired"], [c for c in cs if c["status"] == "expiring"]
    alert("certs_expired", "high", len(expired), (COMPANY_MAN, APPROVER))
    alert("certs_expiring", "medium", len(expiring), (COMPANY_MAN, APPROVER))
    alert("maintenance_due", "high", len(due), (COMPANY_MAN, APPROVER))
    alert("spares_low", "medium", len(low), (COMPANY_MAN, APPROVER))
    inc = incidents or []
    lt = [i for i in hse_logic.in_period(inc, start, end) if i["incident_kind"] == "Lost time"]
    repeat = repairs_logic.repeat_failures(repairs or [], today)
    alert("hse_lost_time", "high", len(lt), (COMPANY_MAN, APPROVER))
    alert("hse_open_old", "medium", hse_logic.summarize(inc, today)["open_old"], (COMPANY_MAN, APPROVER))
    alert("repeat_failure", "high", len(repeat), (COMPANY_MAN, APPROVER))
    alert("dq_rig_count", "high", 1 if len(rigs) != expected_rigs else 0, (APPROVER,))
    alert("dq_fingerprint", "high", len(fp_bad), (APPROVER,))
    alert("dq_hours_not_operating", "medium", len(non_op), (APPROVER,))
    return {
        "kind": kind, "period_start": str(start), "period_end": str(end), "as_of": str(today), "boundary": BOUNDARY,
        "status_mix": status_mix, "rigs_total": len(rigs), "expected_rigs": expected_rigs,
        "hours_per_rig": dict(sorted(hours_per_rig.items())), "missing_reports": missing, "unsigned_drafts": drafts, "draft_aging": aging,
        "proposals_pending": pending, "overdue_items": overdue, "billing": {k: billing.get(k) for k in ("total_hours", "total_amount", "rows_without_rate", "amount_complete")},
        "dq": {"fingerprint_missing": fp_bad, "hours_on_non_operating": non_op}, "alerts": alerts,
        "ops": {"low_stock": [x["part_code"] for x in low], "maintenance_due": [f"{x['rig']}: {x['equipment']}" for x in due], "certs_expired": [c["person_name"] for c in expired], "certs_expiring": [c["person_name"] for c in expiring], "repeat_failures": [f"{x['rig']}: {x['equipment']} x{x['count']}" for x in repeat]},
        "tracker_note": "Decisions and actions are as written in the review, not live.",
    }


def recipients(alerts, role: str):
    """Alerts one role should be told about."""
    return [a for a in alerts if role in a["roles"]]
