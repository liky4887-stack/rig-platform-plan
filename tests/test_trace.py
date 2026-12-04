"""Every figure the tools read must be on the review line the tools say it came from."""
import unittest

from rigplan.cost import CostModel
from rigplan.schedule import Schedule
from rigplan.source import Source
from rigplan.tracker import Review


class TraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = Source.load()

    def test_cost_rows_are_on_their_lines(self):
        m = CostModel(self.src)
        for r in m.rows:
            self.assertTrue(self.src.line(r.line).lstrip("| ").startswith(str(r.n)), r)

    def test_schedule_rows_are_on_their_lines(self):
        for r in Schedule(self.src).rows:
            self.assertIn(r.dates, self.src.line(r.line))

    def test_register_and_checklist_lines(self):
        rv = Review(self.src)
        for d in rv.decisions:
            self.assertTrue(self.src.line(d.line).startswith(f"| {d.id} |"), d)
        for f in rv.findings:
            self.assertIn(f"**{f.id}.", self.src.line(f.line))
        for g in rv.gaps:
            self.assertEqual(self.src.line(g[0])[2:].strip(), g[1])


if __name__ == "__main__":
    unittest.main()
