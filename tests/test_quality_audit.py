import datetime as dt
import json
import unittest

from rig_platform.logic import audit, quality

T = dt.date(2027, 5, 30)


class QualityTests(unittest.TestCase):
    def test_components_and_average(self):
        rigs = [{"name": "A", "current_status": "Operating"}, {"name": "B", "current_status": "Idle"}, {"name": "C", "current_status": "Operating"}]
        reps = [{"rig": "A", "report_date": "2027-05-30", "tour": f"Tour {i}", "docstatus": 1 if i == 1 else 0} for i in (1, 2, 3)] + [
            {"rig": "A", "report_date": "2027-05-30", "tour": "Tour 1", "docstatus": 2},  # cancelled does not count
            {"rig": "A", "report_date": "2027-01-01", "tour": "Tour 1", "docstatus": 1},  # outside the window
            {"rig": "B", "report_date": "2027-05-29", "tour": "Tour 1", "docstatus": 0}]
        a, b, c = quality.per_rig(rigs, reps, T)
        self.assertEqual((a["reports"], a["expected"], a["coverage_pct"], a["signed_pct"], a["score"]), (3, 90, 3.3, 33.3, 18.3))
        self.assertEqual((b["expected"], b["coverage_pct"], b["signed_pct"], b["score"]), (None, None, 0.0, None))  # not operating: no expectation, no score
        self.assertEqual((c["reports"], c["coverage_pct"], c["signed_pct"], c["score"]), (0, 0.0, None, None))  # nothing to divide by is not 0 %

    def test_coverage_never_over_100(self):
        reps = [{"rig": "A", "report_date": str(T - dt.timedelta(days=d)), "tour": f"Tour {i}", "docstatus": 1} for d in range(30) for i in (1, 2, 3)]
        self.assertEqual(quality.per_rig([{"name": "A", "current_status": "Operating"}], reps, T)[0]["score"], 100.0)


class AuditTests(unittest.TestCase):
    def test_field_names_only_and_sorted(self):
        rows = [{"creation": "2027-05-01 10:00:00.1", "owner": "a@x", "ref_doctype": "Daily Report", "docname": 5, "data": json.dumps({"changed": [["reopen_reason", None, "secret text"]], "added": [], "removed": [], "row_changed": [["activities", 0, "r", []]]})},
                {"creation": "2027-05-02 09:00:00", "owner": "b@x", "ref_doctype": "Spare Part", "docname": "P1", "data": "not json"}]
        out = audit.summarize(rows)
        self.assertEqual([x["name"] for x in out], ["P1", "5"])
        self.assertEqual(out[1]["fields"], ["activities", "reopen_reason"])
        self.assertNotIn("secret", json.dumps(out))
        self.assertEqual(out[0]["fields"], [])
