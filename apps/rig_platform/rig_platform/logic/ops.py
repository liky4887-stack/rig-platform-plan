"""Spares, maintenance by running hours, crew certificates. Owner-added scope (research list items 5, 6, 4), not in the review.
All thresholds are mine (INFERENCE): MAINT_SOON = 90 percent of the interval, CERT_WARN_DAYS = 30. Nothing here decides for a human."""
import datetime as dt

MAINT_SOON = 0.9
CERT_WARN_DAYS = 30


def spare_status(parts):
    out = []
    for p in parts:
        level = float(p.get("reorder_level") or 0)
        cost = float(p.get("unit_cost") or 0)
        out.append({**p, "low": level > 0 and float(p.get("on_hand") or 0) <= level, "value": round(float(p.get("on_hand") or 0) * cost, 2) if cost else None})
    return out


def maintenance_status(rules):
    """rules: dicts with interval_hours and hours_since (running hours since last service). Hours are daywork hours of signed reports, a proxy (OPEN: equipment run-hours are not recorded)."""
    out = []
    for r in rules:
        iv, hs = float(r["interval_hours"]), float(r["hours_since"] or 0)
        out.append({**r, "pct": round(100 * hs / iv, 1) if iv > 0 else None, "status": "unknown" if iv <= 0 else "due" if hs >= iv else "soon" if hs >= MAINT_SOON * iv else "ok"})
    return out


def cert_status(certs, today):
    out = []
    for c in certs:
        left = (dt.date.fromisoformat(str(c["expiry_date"])[:10]) - today).days
        out.append({**c, "days_left": left, "status": "expired" if left < 0 else "expiring" if left <= CERT_WARN_DAYS else "valid"})
    return sorted(out, key=lambda x: x["days_left"])
