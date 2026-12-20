"""Billable-hours summary. Source: review L125 (R1 records status and hours by person and rate tier and produces billable-hours
summaries for whoever issues invoices; invoicing itself moves in during R1b, L58). Rates are owner data (OPEN): an amount is computed
only for a tier whose rate was entered, otherwise it stays None ("not computed"). No default rate, no guessed tier."""


def summarize(entries, tier_rates):
    """entries: dicts with rig, rate_tier, hours. tier_rates: {tier name: rate or None}.
    Returns rows grouped by (rig, tier), and totals. amount_complete is True only when every row has a rate."""
    groups = {}
    for e in entries:
        key = (e["rig"], e["rate_tier"])
        groups[key] = groups.get(key, 0.0) + float(e["hours"] or 0)
    rows = []
    for (rig, tier), hours in sorted(groups.items()):
        rate = tier_rates.get(tier)
        rate = float(rate) if rate else None  # 0 or empty means not entered
        rows.append({"rig": rig, "rate_tier": tier, "hours": round(hours, 2), "rate": rate, "amount": round(hours * rate, 2) if rate else None})
    priced = [r for r in rows if r["amount"] is not None]
    return {
        "rows": rows,
        "total_hours": round(sum(r["hours"] for r in rows), 2),
        "total_amount": round(sum(r["amount"] for r in priced), 2) if priced else None,
        "rows_without_rate": len(rows) - len(priced),
        "amount_complete": bool(rows) and len(priced) == len(rows),
    }
