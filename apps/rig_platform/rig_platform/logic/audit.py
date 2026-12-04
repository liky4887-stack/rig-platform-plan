"""Change log summary (owner-added, roadmap C5). Reads Frappe Version rows: who changed what and when. It shows field NAMES, never the old or new values,
so the page cannot leak data that the user may not read. Version rows exist only for DocTypes with track_changes on (Daily Report and several others here)."""
import json


def summarize(rows, limit: int = 50) -> list:
    out = []
    for r in rows:
        try:
            data = json.loads(r.get("data") or "{}")
        except ValueError:
            data = {}
        fields = sorted({c[0] for c in data.get("changed", [])} | {c[0] for c in data.get("added", [])} | {c[0] for c in data.get("removed", [])} | {c[0] for c in data.get("row_changed", [])})
        out.append({"when": str(r.get("creation"))[:19], "who": r.get("owner"), "doctype": r.get("ref_doctype"), "name": str(r.get("docname")), "fields": fields})
    out.sort(key=lambda x: x["when"], reverse=True)
    return out[:limit]
