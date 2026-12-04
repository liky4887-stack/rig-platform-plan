import datetime as dt
import unittest

from rig_platform.logic import rollup as r

TODAY = dt.date(2027, 5, 3)
RIGS = [{"name": "A", "current_status": "Operating"}, {"name": "B", "current_status": "Idle"}]
B0 = {"total_hours": 0, "total_amount": None, "rows_without_rate": 0, "amount_complete": False}


def rep(rig, d, tour, ds=0, fp=None):
    return {"name": f"{rig}-{d}-{tour}", "rig": rig, "report_date": d, "tour": tour, "docstatus": ds, "fingerprint": fp}


def build(kind="Daily", rigs=RIGS, reports=(), hours=(), props=(), items=(), bill=B0, exp=2):
    return r.build(kind, TODAY, rigs, list(reports), list(hours), list(props), list(items), bill, exp)


class RollupTests(unittest.TestCase):
    def test_periods(self):
        self.assertEqual(r.period("Daily", TODAY), (dt.date(2027, 5, 2),) * 2)
        self.assertEqual(r.period("Weekly", TODAY), (dt.date(2027, 4, 26), dt.date(2027, 5, 2)))

    def test_missing_reports_only_for_operating_rigs_per_tour(self):
        s = build(reports=[rep("A", "2027-05-02", "Tour 1", 1, "x" * 12)])
        self.assertEqual([(m["rig"], m["tour"]) for m in s["missing_reports"]], [("A", "Tour 2"), ("A", "Tour 3")])
        self.assertEqual(build("Weekly")["missing_reports"].__len__(), 21)

    def test_cancelled_report_does_not_count(self):
        s = build(reports=[rep("A", "2027-05-02", t, 2) for t in r.TOURS])
        self.assertEqual(len(s["missing_reports"]), 3)

    def test_draft_aging_and_alert(self):
        s = build(reports=[rep("A", "2027-05-02", "Tour 1"), rep("A", "2027-04-28", "Tour 2")])
        self.assertEqual(s["draft_aging"], {"0-1": 1, "2-3": 0, "4+": 1})
        self.assertEqual(s["unsigned_drafts"][0]["age_days"], 5)
        self.assertEqual(next(a for a in s["alerts"] if a["code"] == "draft_aging")["count"], 1)

    def test_overdue_items_skip_closed_and_undated(self):
        items = [{"id": "D1", "kind": "decision", "title": "t", "who": "w", "due": "2027-05-01", "status": "Open"},
                 {"id": "D2", "kind": "decision", "title": "t", "who": "w", "due": "2027-05-01", "status": "Approved"},
                 {"id": "D3", "kind": "action", "title": "t", "who": "w", "due": None, "status": "Open"},
                 {"id": "D4", "kind": "action", "title": "t", "who": "w", "due": "2027-05-03", "status": "Open"}]
        self.assertEqual([i["id"] for i in build(items=items)["overdue_items"]], ["D1"])

    def test_hours_in_period_and_data_quality(self):
        hours = [{"rig": "A", "rate_tier": "T", "hours": 5, "entry_date": "2027-05-02"}, {"rig": "B", "rate_tier": "T", "hours": 2, "entry_date": "2027-05-02"}, {"rig": "A", "rate_tier": "T", "hours": 9, "entry_date": "2027-04-01"}]
        s = build(hours=hours)
        self.assertEqual(s["hours_per_rig"], {"A": 5.0, "B": 2.0})
        self.assertEqual(s["dq"]["hours_on_non_operating"], ["B"])
        self.assertEqual(len(build(exp=12)["alerts"]) > 0 and [a for a in build(exp=12)["alerts"] if a["code"] == "dq_rig_count"][0]["count"], 1)

    def test_signed_report_without_fingerprint_is_flagged(self):
        s = build(reports=[rep("A", "2027-05-02", "Tour 1", 1, None)])
        self.assertEqual(s["dq"]["fingerprint_missing"], ["A-2027-05-02-Tour 1"])

    def test_pending_proposals_counted_never_decided(self):
        s = build(props=[{"status": "Pending"}, {"status": "Approved"}, {"status": "Pending"}])
        self.assertEqual(s["proposals_pending"], 2)

    def test_roles_get_their_alerts_and_boundary_is_stated(self):
        s = build()
        self.assertEqual({a["code"] for a in r.recipients(s["alerts"], r.COMPANY_MAN)}, {"missing_reports"})
        self.assertIn("never signs", s["boundary"])

    def test_no_alerts_when_all_in_order(self):
        s = build(reports=[rep("A", "2027-05-02", t, 1, "f" * 12) for t in r.TOURS])
        self.assertEqual(s["alerts"], [])

    def test_module_never_references_signing_or_approving_calls(self):
        import inspect
        src = inspect.getsource(r)
        for bad in (".submit(", "approve(", "reject("):
            self.assertNotIn(bad, src)
        from pathlib import Path
        j = (Path(r.__file__).resolve().parent.parent / "jobs.py").read_text()
        for bad in (".submit(", "approve(", "reject(", "docstatus = 1", '"status": "Approved"'):
            self.assertNotIn(bad, j)
