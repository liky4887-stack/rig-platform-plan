"""CSV import checks, pure. Owner-added (roadmap C2): the owner-pending data (rigs, rate tiers, code classes, certificates, spares) goes in fast.
All-or-nothing: one bad row blocks the whole file. Errors are codes, the UI translates them. No row is written here."""
import csv
import datetime as dt
import io

MAX_ROWS = 500
CERT_KINDS = "Well control\nRigPass\nMedical\nOther"

# (field, type, required, options)
SPECS = {
    "Rig": [("rig_name", "Data", True, None), ("current_status", "Select", True, "Operating\nBeing prepared\nIdle"), ("is_pilot_rig", "Check", False, None)],
    "Rate Tier": [("tier_name", "Data", True, None), ("rate", "Float", False, None)],
    "Code Class": [("code", "Int", True, None), ("activity_class", "Select", True, "Productive\nStandby\nDown\nOther")],
    "Crew Certificate": [("person_name", "Data", True, None), ("certificate_kind", "Select", True, CERT_KINDS), ("certificate_number", "Data", False, None), ("expiry_date", "Date", True, None), ("rig", "Link", False, None)],
    "Spare Part": [("part_code", "Data", True, None), ("part_name", "Data", False, None), ("rig", "Link", False, None), ("on_hand", "Float", False, None), ("reorder_level", "Float", False, None), ("unit_cost", "Float", False, None)],
}
KEY = {"Rig": "rig_name", "Rate Tier": "tier_name", "Code Class": "code", "Spare Part": "part_code"}


def _cell(kind, raw):
    v = (raw or "").strip()
    if v == "":
        return None, None
    if kind == "Int":
        return (int(v), None) if v.lstrip("-").isdigit() else (None, "bad_number")
    if kind == "Float":
        try:
            return float(v), None
        except ValueError:
            return None, "bad_number"
    if kind == "Date":
        try:
            return str(dt.date.fromisoformat(v)), None
        except ValueError:
            return None, "bad_date"
    if kind == "Check":
        return (1, None) if v.lower() in ("1", "yes", "true", "نعم") else (0, None) if v.lower() in ("0", "no", "false", "لا") else (None, "bad_option")
    return v, None


def parse(doctype: str, text: str) -> dict:
    spec = SPECS[doctype]
    names = [s[0] for s in spec]
    errors, rows = [], []
    reader = csv.reader(io.StringIO((text or "").strip("\ufeff\n ")))
    data = [r for r in reader if any(c.strip() for c in r)]
    if not data:
        return {"rows": [], "errors": [{"line": 0, "code": "empty"}], "count": 0}
    header = [h.strip() for h in data[0]]
    for req in (s[0] for s in spec if s[2]):
        if req not in header:
            errors.append({"line": 1, "code": "missing_column", "field": req})
    for h in header:
        if h not in names:
            errors.append({"line": 1, "code": "unknown_column", "field": h})
    if errors:
        return {"rows": [], "errors": errors, "count": 0}
    if len(data) - 1 > MAX_ROWS:
        return {"rows": [], "errors": [{"line": 0, "code": "too_many_rows"}], "count": 0}
    seen = set()
    for n, raw in enumerate(data[1:], start=2):
        row = {}
        for (field, kind, required, options), col in ((s, header.index(s[0]) if s[0] in header else None) for s in spec):
            if col is None:
                continue
            val, err = _cell(kind, raw[col] if col < len(raw) else "")
            if err:
                errors.append({"line": n, "code": err, "field": field})
            elif val is None and required:
                errors.append({"line": n, "code": "required", "field": field})
            elif val is not None and kind == "Select" and val not in options.split("\n"):
                errors.append({"line": n, "code": "bad_option", "field": field})
            elif val is not None:
                row[field] = val
        key = KEY.get(doctype)
        if key and key in row:
            if row[key] in seen:
                errors.append({"line": n, "code": "dup_in_file", "field": key})
            seen.add(row[key])
        rows.append(row)
    return {"rows": rows, "errors": errors, "count": len(rows)}
