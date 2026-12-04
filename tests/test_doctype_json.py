"""Static checks of the DocType JSON files. They do NOT load the files into Frappe; a real site does that in CI."""
import json
import unittest
from pathlib import Path

from rig_platform.logic import daily_report as dr
from rig_platform.logic import status as st

ROOT = Path(__file__).resolve().parent.parent / "apps" / "rig_platform" / "rig_platform" / "rig_platform" / "doctype"
FIELDTYPES = {"Data", "Select", "Check", "Link", "Float", "Int", "Date", "Datetime", "Text", "Small Text", "JSON", "Table", "Section Break"}


def load():
    return {p.stem: json.loads(p.read_text()) for p in ROOT.glob("*/*.json")}


class DocTypeJson(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dts = load()
        cls.names = {d["name"] for d in cls.dts.values()}

    def test_eight_doctypes(self):
        self.assertEqual(len(self.dts), 8)

    def test_field_order_matches_fields(self):
        for d in self.dts.values():
            self.assertEqual(d["field_order"], [f["fieldname"] for f in d["fields"]], d["name"])
            self.assertEqual(len({f["fieldname"] for f in d["fields"]}), len(d["fields"]), d["name"])

    def test_fieldtypes_and_links(self):
        for d in self.dts.values():
            for f in d["fields"]:
                self.assertIn(f["fieldtype"], FIELDTYPES, f"{d['name']}.{f['fieldname']}")
                if f["fieldtype"] in ("Link", "Table"):
                    self.assertTrue(f["options"] in self.names or f["options"] == "User", f"{d['name']}.{f['fieldname']} -> {f['options']}")

    def test_files_sit_in_matching_folders_with_controllers(self):
        for p in ROOT.glob("*/*.json"):
            self.assertTrue(p.with_suffix(".py").exists(), p)
            self.assertEqual(p.parent.name, p.stem)

    def test_status_options_equal_the_logic(self):
        for name in ("Rig", "Rig Status Change"):
            f = next(x for x in self.dts[name.lower().replace(" ", "_")]["fields"] if x["fieldtype"] == "Select")
            self.assertEqual(tuple(f["options"].split("\n")), st.STATUSES)

    def test_tour_options_equal_the_logic(self):
        f = next(x for x in self.dts["daily_report"]["fields"] if x["fieldname"] == "tour")
        self.assertEqual(tuple(f["options"].split("\n")), dr.TOURS)

    def test_child_tables_have_no_permissions_and_parents_do(self):
        for d in self.dts.values():
            self.assertEqual(bool(d.get("istable")), d["permissions"] == [], d["name"])

    def test_daily_report_is_submittable_and_carries_signature_fields(self):
        d = self.dts["daily_report"]
        self.assertEqual(d["is_submittable"], 1)
        names = {f["fieldname"] for f in d["fields"]}
        self.assertTrue({"signed_by", "app_build", "fingerprint", "total_daywork"} <= names)

    def test_open_items_are_marked_in_descriptions(self):
        rate = next(f for f in self.dts["rate_tier"]["fields"] if f["fieldname"] == "rate")
        self.assertIn("OPEN", rate["description"])
        self.assertNotIn("default", rate)  # no invented rate


if __name__ == "__main__":
    unittest.main()
