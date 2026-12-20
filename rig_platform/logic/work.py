"""Per-role short lists (owner-added, roadmap C3 second half). Reads the same roll-up summary the scheduler stores (rollup.build), so the numbers are the
roll-up's, not new ones. It only selects and orders; it never signs, approves or changes anything."""
from . import rollup

LIMIT = 10
ADMIN_ROLES = {"Administrator", "System Manager"}


def select(summary: dict, roles) -> dict:
    roles = set(roles or ())
    # Decided first (owner/main, v28 CI): Administrator and System Manager get the read-only all-alerts view, even though Frappe gives Administrator every role.
    admin = bool(roles & ADMIN_ROLES)
    cm, ap = (False, False) if admin else (rollup.COMPANY_MAN in roles, rollup.APPROVER in roles)
    if cm or ap:
        alerts = [a for a in summary.get("alerts", []) if (cm and rollup.COMPANY_MAN in a["roles"]) or (ap and rollup.APPROVER in a["roles"])]
    else:
        alerts = list(summary.get("alerts", []))  # viewer or other: everything, read only
    order = {"high": 0, "medium": 1, "info": 2}
    alerts.sort(key=lambda a: (order.get(a["severity"], 3), a["code"]))
    out = {"as_of": summary.get("as_of"), "role": "company_man" if cm else "approver" if ap else "viewer", "alerts": alerts}
    if cm or not ap:
        out["missing"] = summary.get("missing_reports", [])[:LIMIT]
        out["missing_total"] = len(summary.get("missing_reports", []))
        out["drafts"] = summary.get("unsigned_drafts", [])[:LIMIT]
    if ap or not cm:
        out["overdue"] = summary.get("overdue_items", [])[:LIMIT]
        out["overdue_total"] = len(summary.get("overdue_items", []))
        out["proposals_pending"] = summary.get("proposals_pending", 0)
    return out
