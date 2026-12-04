import unittest

from rigplan.source import Source, SourceError, money_range, money_values, number

TEXT = """# Title
## A
| h1 | h2 |
|---|---|
| x | **$1.5M-$2M** |
| y | none |

## B
plain line $47.5k to $119k
"""


class MoneyTests(unittest.TestCase):
    def test_units_to_thousands(self):
        self.assertEqual(money_values("$293k and $1.28M and $5"), [293.0, 1280.0, 0.005])

    def test_range(self):
        self.assertEqual(money_range("$140k-$340k"), (140.0, 340.0))
        self.assertEqual(money_range("$47.5k to $119k"), (47.5, 119.0))

    def test_single_amount_is_degenerate_range(self):
        self.assertEqual(money_range("effort, $0 (7,400-8,700 hours)"), (0.0, 0.0))

    def test_no_amount_fails_loudly(self):
        with self.assertRaises(SourceError):
            money_range("none")

    def test_number(self):
        self.assertEqual(number("16,040"), 16040.0)


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.s = Source(TEXT)

    def test_table_rows_carry_line_numbers(self):
        t = self.s.table("## A")
        self.assertEqual(t.header, ("h1", "h2"))
        self.assertEqual([r.line for r in t.rows], [5, 6])
        self.assertEqual(t.rows[0].cells[1], "$1.5M-$2M")

    def test_section_bounds(self):
        self.assertEqual(self.s.section("## A"), (2, 8))

    def test_grab_returns_line(self):
        ln, m = self.s.grab(r"\$([\d.]+)k to", "## B")
        self.assertEqual((ln, m.group(1)), (9, "47.5"))

    def test_missing_pattern_fails_loudly(self):
        with self.assertRaises(SourceError):
            self.s.grab(r"nope")
        with self.assertRaises(SourceError):
            self.s.table("## A", 3)
        with self.assertRaises(SourceError):
            self.s.section("## Z")


if __name__ == "__main__":
    unittest.main()
