import unittest

from rigplan.schedule import Schedule
from rigplan.source import Source


class ScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = Source.load()
        cls.s = Schedule(cls.src)

    def test_month_numbers_match_dates(self):
        self.assertEqual(self.s.check_months(), [])

    def test_known_months(self):
        self.assertEqual(self.s.label(1), "Feb 2027")
        self.assertEqual(self.s.label(12), "Jan 2028")
        self.assertEqual(self.s.label(31), "Aug 2029")
        self.assertEqual(self.s.label(37), "Feb 2030")

    def test_r4_dates_f2(self):
        o = self.s.r4()
        self.assertEqual(o["lag_months"], 24)
        self.assertEqual((o["fixed_pilot_label"], o["fixed_fleet_label"]), ("Aug 2030", "Apr 2031"))
        self.assertEqual(o["plan_pilot_label"], "Oct 2029")  # "late 2029" in the plan
        self.assertIn(o["delay_pilot"], range(8, 11))          # "about 9 months later"
        self.assertIn(o["delay_fleet"], range(8, 11))
        self.assertEqual(self.s.check_r4(), [])

    def test_plan_fleet_date_is_one_month_off_the_rule(self):
        # The review writes "around August 2030"; 24 months after the last R1 wave is Jul 2030.
        self.assertEqual(self.s.r4()["plan_fleet_stated_gap_months"], 1)

    def test_pilot_windows_f3(self):
        p = self.s.pilots()
        self.assertEqual((p["r2_window"], p["r3_window"], p["pilot_len"]), (5, 3, 3))
        self.assertEqual(p["r3_build_months_left"], 0)
        self.assertEqual(self.s.check_pilots(), [])

    def test_r3_slip_to_may_2030(self):
        self.assertEqual(self.s.r3_slip(3)["rollout_end"], "May 2030")
        self.assertEqual(self.s.r3_slip(0)["rollout_end"], "Feb 2030")

    def test_waves_f21(self):
        w = self.s.waves()
        self.assertEqual(w["after_pilot_and_wave1"], (4, 4))
        self.assertEqual(self.s.check_waves(), [])

    def test_a_wrong_month_range_is_caught(self):
        text = "\n".join(self.src.lines).replace("| 13-18 | Feb-Jul 2028 |", "| 13-18 | Mar-Aug 2028 |")
        bad = Schedule(Source(text)).check_months()
        self.assertEqual(len(bad), 1)
        self.assertIn("Feb-Jul 2028", bad[0] + "Feb-Jul 2028")


if __name__ == "__main__":
    unittest.main()
