import datetime as dt
import unittest

from rig_platform.logic import gates as g
from rig_platform.logic import status as st


def fleet(pilot_operating=True):
    f = {f"R{i:02d}": (st.OPERATING if i <= 7 else st.IDLE) for i in range(1, 13)}
    if not pilot_operating:  # still 7 operating and 5 not, but the pilot rig is one of the five
        f["R01"], f["R12"] = st.IDLE, st.OPERATING
    return f


class GateTests(unittest.TestCase):
    def test_four_weeks_in_a_row(self):
        end = dt.date(2028, 1, 15)
        days = [end - dt.timedelta(days=i) for i in range(28)]
        self.assertTrue(g.consecutive_report_days(days, end))
        self.assertFalse(g.consecutive_report_days(days[:-1], end))
        gap = [d for d in days if d != end - dt.timedelta(days=10)]
        self.assertFalse(g.consecutive_report_days(gap, end))

    def test_offline_rule(self):
        self.assertTrue(g.offline_ok(7, 0))
        self.assertFalse(g.offline_ok(6.9, 0))
        self.assertFalse(g.offline_ok(7, 1))

    def test_gate_passes_only_when_every_item_is_true(self):
        ok = {c: True for c in g.R1_CRITERIA}
        self.assertTrue(g.r1_gate(ok).passed)
        self.assertFalse(g.r1_gate({**ok, "performance_targets_met": False}).passed)
        r = g.r1_gate({**ok, "performance_targets_met": None})
        self.assertFalse(r.passed)
        self.assertEqual(r.missing, ["performance_targets_met"])
        self.assertEqual(g.r1_gate({}).failed, [])

    def test_unknown_criterion_refused(self):
        with self.assertRaises(ValueError):
            g.r1_gate({"vibes": True})

    def test_waves_match_the_review(self):
        w = g.plan_waves(fleet(), "R01")
        self.assertEqual([len(x) for x in w], [3, 4, 4])
        self.assertEqual(w[0], ["R02", "R03", "R08"])  # two operating, one non-operating
        self.assertTrue(all(r in {"R04", "R05", "R06", "R07"} for r in w[1]))
        self.assertEqual(sorted(sum(w, []) + ["R01"]), sorted(fleet()))

    def test_waves_refuse_a_fleet_that_does_not_fit(self):
        with self.assertRaises(ValueError):
            g.plan_waves(fleet(pilot_operating=False), "R01")
        with self.assertRaises(ValueError):
            g.plan_waves(fleet(), "R99")


if __name__ == "__main__":
    unittest.main()
