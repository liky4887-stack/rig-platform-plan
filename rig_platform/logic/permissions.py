"""Role and permission matrix. INFERENCE: the review gives no role list (L111 says Frappe roles, D16 L310 is the
permissions item). Only the company man (signer, L59) and "AI proposes, people approve" (L49, L112) are in the file.
The three roles below are the smallest set those lines need. The owner's real list is OPEN (docs/PLAN.md section 5).
"""
from __future__ import annotations

COMPANY_MAN = "Rig Company Man"
APPROVER = "Rig Approver"
VIEWER = "Rig Viewer"
ADMIN = "System Manager"
ROLES = (COMPANY_MAN, APPROVER, VIEWER)
CLIENT = "Rig Client"  # owner-added (research item 15): read-only portal user, outside ROLES on purpose; sees only client-visible controlled documents
CLIENT_READ = ("Controlled Document",)

R, W, C, S = "read", "write", "create", "submit"

MATRIX = {
    "Rig": {COMPANY_MAN: (R,), APPROVER: (R,), VIEWER: (R,)},
    "Rig Status Change": {COMPANY_MAN: (R, W, C), APPROVER: (R,), VIEWER: (R,)},
    "Rate Tier": {COMPANY_MAN: (R,), APPROVER: (R,), VIEWER: (R,)},
    "Rig Hours Entry": {COMPANY_MAN: (R, W, C), APPROVER: (R,), VIEWER: (R,)},
    "Daily Report": {COMPANY_MAN: (R, W, C, S), APPROVER: (R,), VIEWER: (R,)},
    "Copilot Proposal": {COMPANY_MAN: (R, C), APPROVER: (R, W, C), VIEWER: (R,)},
    "Automation Report": {COMPANY_MAN: (R,), APPROVER: (R,), VIEWER: (R,)},
    "Code Class": {COMPANY_MAN: (R,), APPROVER: (R,), VIEWER: (R,)},
    "Spare Part": {COMPANY_MAN: (R, W, C), APPROVER: (R,), VIEWER: (R,)},
    "Maintenance Rule": {COMPANY_MAN: (R, W, C), APPROVER: (R,), VIEWER: (R,)},
    "Crew Certificate": {COMPANY_MAN: (R, W, C), APPROVER: (R,), VIEWER: (R,)},
    "HSE Incident": {COMPANY_MAN: (R, W, C), APPROVER: (R,), VIEWER: (R,)},
    "Repair Log": {COMPANY_MAN: (R, W, C), APPROVER: (R,), VIEWER: (R,)},
    "IADC Code": {COMPANY_MAN: (R,), APPROVER: (R,), VIEWER: (R,)},
    "WITSML Curve Map": {COMPANY_MAN: (R,), APPROVER: (R,), VIEWER: (R,)},
    "Controlled Document": {COMPANY_MAN: (R, W, C), APPROVER: (R,), VIEWER: (R,)},
    "Crew Member": {COMPANY_MAN: (R, W, C), APPROVER: (R,), VIEWER: (R,)},  # owner's sketch 2026-12-03: crew on board / off rig
}

# These records are viewable in Desk, but only the guarded maintenance service can write them.
SERVICE_ONLY = ("Rig Maintenance Order", "Rig Maintenance Reversal")
for doctype in SERVICE_ONLY:
    MATRIX[doctype] = {role: (R,) for role in ROLES}

MATRIX["Rig Meter Reading"] = {COMPANY_MAN: (R, C), APPROVER: (R,), VIEWER: (R,)}

ADMIN_RIGHTS = {"read": 1, "write": 1, "create": 1, "delete": 1, "export": 1, "report": 1, "print": 1, "email": 1, "share": 1}


def permission_rows(doctype: str, submittable: bool = False) -> list:
    if doctype in SERVICE_ONLY:
        return [{"role": role, "read": 1, "report": 1, "export": 0} for role in (ADMIN, *ROLES)]
    if doctype == "Rig Meter Reading":
        return [
            {"role": role, "read": 1, "report": 1, "export": 0,
             **({"create": 1} if role in (ADMIN, COMPANY_MAN) else {})}
            for role in (ADMIN, *ROLES)
        ]
    rows = [{"role": ADMIN, **ADMIN_RIGHTS, **({"submit": 1, "cancel": 1, "amend": 1} if submittable else {})}]
    for role in ROLES:
        rights = MATRIX[doctype][role]
        row = {"role": role, **{r: 1 for r in rights}}
        if R in rights:
            row.update({"report": 1, "export": 0})
        rows.append(row)
    if doctype in CLIENT_READ:
        rows.append({"role": CLIENT, "read": 1, "report": 0, "export": 0})
    return rows


def allowed(doctype: str, role: str, right: str) -> bool:
    return right in MATRIX[doctype].get(role, ())


def home_page(roles) -> str:
    """Role-based home (owner-added, roadmap C3). The company man and the approver land on their short list (work page), others on the overview.
    A landing choice only, not a permission: every page still checks its own access. The first matching role wins (company man before approver)."""
    roles = set(roles or ())
    if is_client_only(roles):
        return "documents"
    if COMPANY_MAN in roles and ADMIN not in roles:
        return "work"
    if APPROVER in roles and ADMIN not in roles:
        return "work"
    return "overview"


def is_client_only(roles) -> bool:
    """A client sees the documents page and nothing else. Any internal role or System Manager removes the restriction."""
    roles = set(roles or ())
    return CLIENT in roles and not (roles & set(ROLES)) and ADMIN not in roles


def client_may_read_document(doc: dict) -> bool:
    """Row rule for the client role: only documents marked client-visible."""
    return bool(doc.get("client_visible"))
