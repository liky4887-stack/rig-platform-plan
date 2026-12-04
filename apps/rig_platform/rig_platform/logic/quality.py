"""Data-quality per rig (owner-added, roadmap C6). Components only plus one plain average, no hidden weights. Window: the last 30 days up to today (my choice, INFERENCE).
coverage_pct  = live reports found / expected slots, for an OPERATING rig (3 tours per day, same expectation as the roll-up).
signed_pct    = signed reports / live reports.
Both are None ("not computed") when there is nothing to divide by. score = the plain average of the two when both exist, else None.
It is a reading aid. It does not block or approve anything."""
import datetime as dt

WINDOW_DAYS = 30
TOURS = 3


def per_rig(rigs, reports, today: dt.date, window: int = WINDOW_DAYS) -> list:
    start = today - dt.timedelta(days=window - 1)
    out = []
    for r in sorted(rigs, key=lambda x: x["name"]):
        mine = [x for x in reports if x["rig"] == r["name"] and x.get("docstatus", 0) < 2 and start <= dt.date.fromisoformat(str(x["report_date"])[:10]) <= today]
        slots = {(str(x["report_date"])[:10], x["tour"]) for x in mine}
        signed = len({(str(x["report_date"])[:10], x["tour"]) for x in mine if x.get("docstatus") == 1})
        operating = r.get("current_status") == "Operating"
        expected = window * TOURS if operating else None
        cov = None if not expected else round(100 * min(len(slots), expected) / expected, 1)
        sig = None if not slots else round(100 * signed / len(slots), 1)
        out.append({"rig": r["name"], "status": r.get("current_status") or "none", "reports": len(slots), "expected": expected, "coverage_pct": cov, "signed_pct": sig,
                    "score": None if cov is None or sig is None else round((cov + sig) / 2, 1)})
    return out
