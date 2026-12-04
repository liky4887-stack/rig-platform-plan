import datetime as dt
import unittest

from rig_platform.logic import status as st

D = dt.datetime


class StatusTests(unittest.TestCase):
    def test_three_statuses_only(self):
        self.assertEqual(st.STATUSES, ("Operating", "Being prepared", "Idle"))
        with self.assertRaises(st.StatusError):
            st.validate_status("Stacked")

    def test_hours_by_status_splits_time(self):
        ch = [st.StatusChange("R1", st.IDLE, D(2027, 5, 1)), st.StatusChange("R1", st.OPERATING, D(2027, 5, 1, 12)),
              st.StatusChange("R1", st.PREPARING, D(2027, 5, 2))]
        h = st.hours_by_status(ch, "R1", D(2027, 5, 1), D(2027, 5, 3))
        self.assertEqual(h, {"Operating": 12.0, "Being prepared": 24.0, "Idle": 12.0})
        self.assertEqual(sum(h.values()), 48.0)

    def test_window_clips_and_other_rigs_ignored(self):
        ch = [st.StatusChange("R1", st.OPERATING, D(2027, 5, 1)), st.StatusChange("R2", st.IDLE, D(2027, 5, 1))]
        h = st.hours_by_status(ch, "R1", D(2027, 5, 2), D(2027, 5, 3))
        self.assertEqual(h["Operating"], 24.0)
        self.assertEqual(h["Idle"], 0.0)

    def test_time_before_first_change_is_not_counted(self):
        ch = [st.StatusChange("R1", st.OPERATING, D(2027, 5, 2))]
        h = st.hours_by_status(ch, "R1", D(2027, 5, 1), D(2027, 5, 3))
        self.assertEqual(sum(h.values()), 24.0)

    def test_current_status(self):
        ch = [st.StatusChange("R1", st.IDLE, D(2027, 5, 1)), st.StatusChange("R1", st.OPERATING, D(2027, 5, 3))]
        self.assertIsNone(st.current_status(ch, "R1", D(2027, 4, 30)))
        self.assertEqual(st.current_status(ch, "R1", D(2027, 5, 2)), st.IDLE)
        self.assertEqual(st.current_status(ch, "R1", D(2027, 5, 3)), st.OPERATING)

    def test_bad_window(self):
        with self.assertRaises(st.StatusError):
            st.hours_by_status([], "R1", D(2027, 5, 2), D(2027, 5, 1))

    def test_billable_summary_never_invents_a_rate(self):
        d = dt.date(2027, 5, 1)
        es = [st.HoursEntry("R1", "ana", "T-A", 10, d), st.HoursEntry("R1", "bo", "T-A", 5, d), st.HoursEntry("R1", "bo", "T-B", 2, d)]
        s = st.billable_summary(es)
        self.assertEqual(s["hours_by_rig_tier"][("R1", "T-A")], 15)
        self.assertEqual(s["hours_by_rig_person"][("R1", "bo")], 7)
        self.assertNotIn("amount_by_rig_tier", s)
        s2 = st.billable_summary(es, {"T-A": 2.0})
        self.assertEqual(s2["amount_by_rig_tier"], {("R1", "T-A"): 30.0})
        self.assertEqual(s2["tiers_without_rate"], ["T-B"])

    def test_negative_hours_refused(self):
        with self.assertRaises(st.StatusError):
            st.billable_summary([st.HoursEntry("R1", "ana", "T", -1, dt.date(2027, 5, 1))])

    def test_fleet_view_wants_twelve(self):
        fleet = {f"R{i:02d}": (st.OPERATING if i <= 7 else st.IDLE) for i in range(1, 13)}
        v = st.fleet_view(fleet)
        self.assertTrue(v["complete"])
        self.assertEqual(v["counts"], {"Operating": 7, "Being prepared": 0, "Idle": 5})
        del fleet["R12"]
        self.assertFalse(st.fleet_view(fleet)["complete"])


if __name__ == "__main__":
    unittest.main()
