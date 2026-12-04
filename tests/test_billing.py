import unittest

from rig_platform.logic import billing as b


class BillingTests(unittest.TestCase):
    def test_amount_only_where_rate_entered(self):
        s = b.summarize([{"rig": "R1", "rate_tier": "A", "hours": 10}, {"rig": "R1", "rate_tier": "A", "hours": 2.5}, {"rig": "R2", "rate_tier": "B", "hours": 4}], {"A": 100, "B": None})
        self.assertEqual(s["rows"][0], {"rig": "R1", "rate_tier": "A", "hours": 12.5, "rate": 100.0, "amount": 1250.0})
        self.assertIsNone(s["rows"][1]["amount"])
        self.assertEqual((s["total_hours"], s["total_amount"], s["rows_without_rate"], s["amount_complete"]), (16.5, 1250.0, 1, False))

    def test_zero_rate_is_not_entered(self):
        s = b.summarize([{"rig": "R1", "rate_tier": "A", "hours": 3}], {"A": 0})
        self.assertIsNone(s["total_amount"])
        self.assertFalse(s["amount_complete"])

    def test_empty_and_complete(self):
        e = b.summarize([], {})
        self.assertEqual((e["rows"], e["total_hours"], e["total_amount"], e["amount_complete"]), ([], 0, None, False))
        c = b.summarize([{"rig": "R1", "rate_tier": "A", "hours": 1}], {"A": 50})
        self.assertTrue(c["amount_complete"])


class InvoiceLines(unittest.TestCase):
    def test_only_rated_rows_become_lines(self):
        from rig_platform.logic import invoice

        lines, skipped = invoice.build_lines([{"rig": "R1", "rate_tier": "A", "hours": 12.5, "rate": 100.0}, {"rig": "R2", "rate_tier": "B", "hours": 4, "rate": None}])
        self.assertEqual(lines, [{"description": "R1 / A", "qty": 12.5, "rate": 100.0}])
        self.assertEqual(skipped, ["R2 / B"])
