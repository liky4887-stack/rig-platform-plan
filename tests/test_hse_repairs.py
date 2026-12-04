import datetime as dt
import unittest

from rig_platform.logic import hse, repairs, rollup

T = dt.date(2027, 5, 10)


class HseTests(unittest.TestCase):
    INC = [{"incident_date": "2027-05-01", "incident_kind": "Near miss", "incident_status": "Open"},
           {"incident_date": "2027-04-20", "incident_kind": "Lost time", "lost_days": 3, "incident_status": "Closed"},
           {"incident_date": "2027-05-09", "incident_kind": "First aid", "incident_status": "Open"}]

    def test_summary(self):
        s = hse.summarize(self.INC, T)
        self.assertEqual((s["total"], s["lost_days"], s["days_since_lost_time"], s["open"], s["open_old"]), (3, 3, 20, 2, 1))
        self.assertEqual(s["by_kind"]["Lost time"], 1)

    def test_no_lost_time_record_is_none_not_zero(self):
        self.assertIsNone(hse.summarize([], T)["days_since_lost_time"])


class RepairTests(unittest.TestCase):
    def r(self, d, eq="Pump", cost=0):
        return {"repair_date": d, "rig": "A", "equipment": eq, "repair_cost": cost, "downtime_hours": 2}

    def test_repeat_failure_window_and_case(self):
        rs = [self.r("2027-05-01"), self.r("2027-04-10", "pump "), self.r("2027-03-20"), self.r("2026-12-01"), self.r("2027-05-02", "Top drive")]
        self.assertEqual(repairs.repeat_failures(rs, T), [{"rig": "A", "equipment": "Pump", "count": 3}])

    def test_two_repairs_is_not_repeat(self):
        self.assertEqual(repairs.repeat_failures([self.r("2027-05-01"), self.r("2027-05-02")], T), [])

    def test_cost_per_rig_counts_missing_costs(self):
        c = repairs.cost_per_rig([self.r("2027-05-01", cost=100), self.r("2027-05-02")])
        self.assertEqual(c["A"], {"repairs": 2, "cost": 100.0, "without_cost": 1, "downtime_hours": 4.0})

    def test_rollup_alerts(self):
        rs = [self.r("2027-05-01"), self.r("2027-04-10"), self.r("2027-03-20")]
        s = rollup.build("Daily", T, [], [], [], [], [], {}, 0, incidents=[{"incident_date": "2027-05-09", "incident_kind": "Lost time", "incident_status": "Open"}], repairs=rs)
        codes = {a["code"] for a in s["alerts"]}
        self.assertTrue({"hse_lost_time", "repeat_failure"} <= codes)
