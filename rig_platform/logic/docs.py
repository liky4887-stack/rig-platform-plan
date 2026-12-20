"""Controlled document status, pure (owner-added, research item 15). A document with no valid_until never expires ("no expiry"), it is not guessed.
The 30 day warning matches the crew certificate rule (ops.CERT_WARN_DAYS)."""
import datetime as dt

WARN_DAYS = 30


def status(valid_until, today: dt.date) -> dict:
    if not valid_until:
        return {"status": "no_expiry", "days_left": None}
    left = (dt.date.fromisoformat(str(valid_until)[:10]) - today).days
    return {"status": "expired" if left < 0 else "expiring" if left <= WARN_DAYS else "valid", "days_left": left}


def overview(rows, today: dt.date, client_only: bool = False) -> list:
    """Rows sorted by urgency (expired first, then by days left, no-expiry last). A client only gets the client-visible rows and no internal fields."""
    out = []
    for r in rows:
        if client_only and not r.get("client_visible"):
            continue
        item = {"name": r["name"], "title": r["title"], "doc_kind": r["doc_kind"], "revision": r["revision"], "valid_until": str(r["valid_until"]) if r.get("valid_until") else None,
                "rig": r.get("rig"), "file": r.get("document_file"), **status(r.get("valid_until"), today)}
        if not client_only:
            item["client_visible"] = 1 if r.get("client_visible") else 0
        out.append(item)
    return sorted(out, key=lambda x: (x["days_left"] is None, x["days_left"] if x["days_left"] is not None else 0, x["title"]))
