"""HSE counts from the incident log. Owner-added (research item 8). No rate formulas (no hours-worked source yet, OPEN): counts, lost days and
days since the last lost-time incident. No record means "no record", not zero."""
import datetime as dt

KINDS = ("Near miss", "First aid", "Medical treatment", "Lost time", "Environmental")
OPEN_ALERT_DAYS = 7  # INFERENCE: my threshold for an incident left open


def _d(v):
    return dt.date.fromisoformat(str(v)[:10])


def summarize(incidents, today):
    by_kind = {k: 0 for k in KINDS}
    for i in incidents:
        by_kind[i["incident_kind"]] = by_kind.get(i["incident_kind"], 0) + 1
    lost = sorted(_d(i["incident_date"]) for i in incidents if i["incident_kind"] == "Lost time")
    open_old = [i for i in incidents if i.get("incident_status") != "Closed" and (today - _d(i["incident_date"])).days >= OPEN_ALERT_DAYS]
    return {"total": len(incidents), "by_kind": by_kind, "lost_days": sum(int(i.get("lost_days") or 0) for i in incidents),
            "days_since_lost_time": (today - lost[-1]).days if lost else None, "open": sum(1 for i in incidents if i.get("incident_status") != "Closed"), "open_old": len(open_old)}


def in_period(incidents, start, end):
    return [i for i in incidents if start <= _d(i["incident_date"]) <= end]
