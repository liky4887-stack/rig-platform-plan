import unittest

from rigplan.cost import CostModel, check_build_lines, check_cash
from rigplan.source import Source


class CostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = Source.load()
        cls.m = CostModel(cls.src)

    def test_every_stated_total_is_reproduced(self):
        self.assertEqual(self.m.check(), [])

    def test_thirteen_rows_and_inputs(self):
        self.assertEqual(len(self.m.rows), 13)
        self.assertEqual(self.m.owners, 2)
        self.assertEqual(self.m.months, 37)
        self.assertAlmostEqual(self.m.buffer, 0.15)
        self.assertAlmostEqual(self.m.person_years, 74 / 12)

    def test_f1_break_even_matches_the_review(self):
        low, high = (self.m.break_even_per_owner_year(s) for s in (0, 1))
        _, stated = self.m.f1_break_even_stated()
        self.assertAlmostEqual(low, stated[0], delta=0.2)   # 69.4k
        self.assertAlmostEqual(high, stated[1], delta=0.5)  # 195k

    def test_f1_gaps_match_the_review(self):
        _, (gl, gh) = self.m.f1_stated()
        self.assertAlmostEqual(self.m.gap(0), gl, delta=1.0)   # $155k
        self.assertAlmostEqual(self.m.gap(1), gh, delta=1.0)   # $542k

    def test_percent_cheaper_matches_the_review(self):
        pct = lambda s, r: self.m.pct_cheaper(s, r) * 100
        self.assertAlmostEqual(pct(0, False), 17, delta=1)
        self.assertAlmostEqual(pct(1, False), 21, delta=1)
        self.assertAlmostEqual(pct(1, True), 13, delta=1)
        # The review says "about 10%"; the rows give 10.5%, which rounds to 11%. Within a point.
        self.assertAlmostEqual(pct(0, True), 10.5, delta=0.1)

    def test_worst_case_matches_the_review(self):
        self.assertAlmostEqual(self.m.worst_case(0), 1570, delta=5)
        self.assertAlmostEqual(self.m.worst_case(1), 4450, delta=5)

    def test_slip_cost_matches_f13(self):
        lo, hi = self.m.slip_cost_per_month()
        self.assertAlmostEqual(lo, 12, delta=0.5)
        self.assertAlmostEqual(hi, 29, delta=0.5)

    def test_at_the_break_even_the_gap_is_zero(self):
        for s in (0, 1):
            be = self.m.break_even_per_owner_year(s)
            owner_total = be * self.m.person_years
            self.assertAlmostEqual(self.m.gap(s, owner_total), 0.0, places=6)

    def test_asks_below_and_above_break_even(self):
        cheap = self.m.evaluate_asks([60000, 60000])
        self.assertEqual(cheap[0]["verdict"], "in-house cheaper")
        dear = self.m.evaluate_asks([80000, 80000])
        self.assertEqual(dear[0]["verdict"], "external cheaper")   # 80k > 69.4k in LOW
        self.assertEqual(dear[1]["verdict"], "in-house cheaper")   # 80k < 195k in HIGH
        very = self.m.evaluate_asks([210000, 210000])
        self.assertEqual(very[1]["verdict"], "external cheaper")

    def test_owner_row_at_assumed_rate_changes_nothing(self):
        row = self.m.owner_row.inhouse[0]
        self.assertAlmostEqual(self.m.total_buffered("inhouse", 0, row), self.m.total_buffered("inhouse", 0))

    def test_cash_and_build_lines_sum(self):
        self.assertEqual(check_cash(self.src), [])
        self.assertEqual(check_build_lines(self.src), [])

    def test_a_wrong_cell_is_caught(self):
        text = "\n".join(self.src.lines).replace("$293k-$734k", "$393k-$734k", 1)
        broken = CostModel(Source(text))
        self.assertTrue(any("owner row" in b or "in-house" in b for b in broken.check()))


if __name__ == "__main__":
    unittest.main()
