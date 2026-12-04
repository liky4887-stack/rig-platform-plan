"""Loads the 34 IADC DDR Plus main codes (number and title only) into the IADC Code table. Idempotent. Internal use only (owner decision, Dec 4 2026).
Source and licence note are in data/iadc_main_codes.json. Class mapping for NPT stays the owner's choice (Code Class)."""
import json
from pathlib import Path

import frappe


def import_main_codes() -> int:
    data = json.loads((Path(__file__).resolve().parent.parent / "data" / "iadc_main_codes.json").read_text(encoding="utf-8"))
    added = 0
    for c in data["codes"]:
        if not frappe.db.exists("IADC Code", c["code"]):
            frappe.get_doc({"doctype": "IADC Code", "code": c["code"], "code_kind": "Operation", "title": c["title"]}).insert(ignore_permissions=True)
            added += 1
    return added
