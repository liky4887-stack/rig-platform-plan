import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from rigplan.source import Source
from rigplan.tracker import Review, current, due_list, find_dates, set_status, weekday_problems


class DateTests(unittest.TestCase):
    def test_weekday_and_year(self):
        f = find_dates("Wed Mar 31, 2027. [v3.13] Live by Fri Apr 30 (F6)", 2026)
        self.assertEqual([x.date for x in f], [dt.date(2027, 3, 31), dt.date(2027, 4, 30)])
        self.assertEqual(weekday_problems(f), [])

    def test_month_only(self):
        f = find_dates("Jan 2028 (R1 gate)", 2026)
        self.assertEqual((f[0].date, f[0].precision), (dt.date(2028, 1, 31), "month"))

    def test_wrong_weekday_is_reported(self):
        f = find_dates("Thu Mar 31, 2027", 2026)
        self.assertEqual(len(weekday_problems(f)), 1)  # Mar 31 2027 is a Wednesday

    def test_yearless_date_uses_default_year(self):
        f = find_dates("Mon Dec 7", 2026)
        self.assertTrue(f[0].year_inferred)
        self.assertEqual(weekday_problems(f), [])


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = Review(Source.load())

    def test_review_is_consistent(self):
        self.assertEqual(self.r.check(), [])

    def test_counts(self):
        self.assertEqual(len(self.r.decisions), 17)
        self.assertEqual(len(self.r.actions), 10)
        self.assertEqual(len(self.r.approvals), 6)
        self.assertEqual(len(self.r.findings), 29)  # F1-F28 plus F13b
        self.assertEqual(len(self.r.gaps), 11)

    def test_f1_is_high_and_has_a_line(self):
        f = next(x for x in self.r.findings if x.id == "F1")
        self.assertEqual(f.severity, "High")
        self.assertIn("rate card", f.title)
        self.assertIn("**F1.", self.r.src.line(f.line))

    def test_d17_deadline(self):
        d = self.r.item("D17")
        self.assertEqual(d.due, dt.date(2026, 12, 8))
        self.assertEqual(d.status, "Open")

    def test_legal_counsel_date_is_a_suggestion_not_a_deadline(self):
        c = self.r.item("C9")
        self.assertIsNone(c.due)
        self.assertEqual(c.suggested, dt.date(2027, 1, 15))

    def test_due_list_as_of_review_date(self):
        rows = due_list(self.r.all_items(), {}, dt.date(2026, 12, 4), 7)
        ids = [i.id for _, i in rows]
        self.assertIn("D17", ids)
        self.assertNotIn("D9", ids)      # due Dec 15, 11 days out
        self.assertNotIn("D11", ids)     # approved

    def test_overdue_open_item_appears_with_negative_days(self):
        rows = due_list(self.r.all_items(), {}, dt.date(2026, 12, 9), 0)
        self.assertTrue(any(i.id == "D17" and d < 0 for d, i in rows))

    def test_status_is_stored_locally_and_closes_an_item(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "state.json"
            set_status(p, "D17", "Approved", "signed", dt.datetime(2026, 12, 8, 10, 0))
            st = json.loads(p.read_text())
            self.assertEqual(st["D17"][0]["status"], "Approved")
            self.assertEqual(current(self.r.item("D17"), st).status, "Approved")
            rows = due_list(self.r.all_items(), st, dt.date(2026, 12, 9), 0)
            self.assertNotIn("D17", [i.id for _, i in rows])


if __name__ == "__main__":
    unittest.main()
