import datetime as dt
import unittest

from rig_platform.logic import daily_report as dr

D = dt.datetime
T0, T1 = D(2027, 5, 1, 0), D(2027, 5, 1, 12)


def act(h1, h2, code=2):
    return dr.Activity(D(2027, 5, 1, h1), D(2027, 5, 1, h2), code)


class DailyReportTests(unittest.TestCase):
    def test_total_daywork_is_the_four_hours_added(self):
        self.assertEqual(dr.total_daywork(5, 3, 2, 1.5), 11.5)
        self.assertEqual(dr.total_daywork(None, 0, 0, 0), 0.0)
        with self.assertRaises(dr.ReportError):
            dr.total_daywork(-1, 0, 0, 0)

    def test_clean_time_log(self):
        self.assertEqual(dr.check_time_log([act(0, 6), act(6, 12, 34)], T0, T1), [])
        self.assertEqual(dr.logged_hours([act(0, 6), act(6, 12)]), 12.0)

    def test_problems_are_named(self):
        p = dr.check_time_log([act(0, 7), act(6, 13), act(8, 9, 35), act(9, 9)], T0, T1)
        text = " | ".join(p)
        self.assertIn("overlaps", text)
        self.assertIn("outside the tour window", text)
        self.assertIn("operation code 35", text)
        self.assertIn("end must be after start", text)

    def test_code_zero_is_invalid(self):
        self.assertTrue(dr.check_time_log([act(0, 1, 0)], T0, T1))

    def test_bad_tour_window(self):
        self.assertEqual(dr.check_time_log([], T1, T0), ["tour end must be after tour start"])

    def test_crew_rows(self):
        self.assertEqual(dr.check_crew([{"name": "ana", "hours": 12}]), [])
        self.assertEqual(len(dr.check_crew([{"name": "", "hours": 30}])), 2)

    def test_tour_names(self):
        self.assertEqual(dr.check_tour("Tour 2"), "Tour 2")
        with self.assertRaises(dr.ReportError):
            dr.check_tour("Tour 4")


if __name__ == "__main__":
    unittest.main()
