"""Repeat-failure rule and repair cost per rig. Owner-added (research item 14, rule-based only, no ML: it needs history first).
Thresholds are mine (INFERENCE): 3 repairs of the same equipment on the same rig inside 90 days."""
import datetime as dt

WINDOW_DAYS = 90
REPEAT_COUNT = 3


def repeat_failures(repairs, today):
    seen = {}
    for r in repairs:
        d = dt.date.fromisoformat(str(r["repair_date"])[:10])
        if 0 <= (today - d).days <= WINDOW_DAYS:
            key = (r["rig"], r["equipment"].strip().lower())
            seen.setdefault(key, {"rig": r["rig"], "equipment": r["equipment"], "count": 0})["count"] += 1
    return sorted((v for v in seen.values() if v["count"] >= REPEAT_COUNT), key=lambda v: -v["count"])


def cost_per_rig(repairs):
    out = {}
    for r in repairs:
        o = out.setdefault(r["rig"], {"repairs": 0, "cost": 0.0, "without_cost": 0, "downtime_hours": 0.0})
        o["repairs"] += 1
        o["downtime_hours"] = round(o["downtime_hours"] + float(r.get("downtime_hours") or 0), 2)
        if r.get("repair_cost"):
            o["cost"] = round(o["cost"] + float(r["repair_cost"]), 2)
        else:
            o["without_cost"] += 1
    return dict(sorted(out.items()))
