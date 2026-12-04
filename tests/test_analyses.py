import datetime as dt
import math
import unittest

from rigplan import sweeps
from rigplan.cost import CostModel
from rigplan.schedule import Schedule
from rigplan.source import Source
from rig_platform.logic import offline, signature as sg, volume


class Sweeps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = Source.load()
        cls.cost = CostModel(cls.src)
        cls.sched = Schedule(cls.src)

    def test_crossover_equals_closed_form_break_even(self):
        for s in (0, 1):
            self.assertAlmostEqual(sweeps.crossover_ask_k(self.cost, s), self.cost.break_even_per_owner_year(s), places=6)

    def test_verdict_flips_once_as_the_ask_rises(self):
        rows = sweeps.ask_sweep(self.cost, range(40, 301, 10))
        for name in ("LOW", "HIGH"):
            col = [r[name] for r in rows]
            self.assertEqual(col, sorted(col, key=lambda v: v != "in-house cheaper"))  # all cheaper first, then external
            self.assertIn("in-house cheaper", col)
            self.assertIn("external cheaper", col)

    def test_gap_falls_as_ask_rises(self):
        g = [r["LOW_gap_k"] for r in sweeps.ask_sweep(self.cost)]
        self.assertEqual(g, sorted(g, reverse=True))

    def test_slip_sweep_matches_review_may_2030_and_grows_linearly(self):
        rows = sweeps.slip_sweep(self.sched, self.cost, 12)
        self.assertEqual(rows[0]["rollout_end"], "Feb 2030")
        self.assertEqual(rows[3]["rollout_end"], "May 2030")
        self.assertEqual(rows[0]["cost_low_k"], 0)
        lo, hi = self.cost.slip_cost_per_month()
        self.assertAlmostEqual(rows[12]["cost_high_k"], round(hi * 12, 1))
        self.assertEqual(len(rows), 13)


class Offline(unittest.TestCase):
    def test_seven_days_offline_no_loss_with_a_dropped_connection(self):
        r = offline.days_offline_without_loss(offline.Tablet(), offline.Server(), 7)
        self.assertEqual((r["created"], r["stored"], r["lost"]), (21, 21, 0))
        self.assertTrue(r["first"]["stopped"])
        self.assertEqual(r["third"], {"stored": 0, "duplicate": 0, "conflict": 0, "stopped": False})

    def test_resend_is_idempotent(self):
        s = offline.Server()
        q = offline.QueuedReport("c1", "R1", dt.date(2027, 1, 1), "Tour 1")
        self.assertEqual(s.receive(q), "stored")
        self.assertEqual(s.receive(q), "duplicate")

    def test_same_slot_new_client_id_is_a_conflict_and_never_overwrites(self):
        s = offline.Server()
        a = offline.QueuedReport("c1", "R1", dt.date(2027, 1, 1), "Tour 1", {"v": 1})
        b = offline.QueuedReport("c2", "R1", dt.date(2027, 1, 1), "Tour 1", {"v": 2})
        s.receive(a)
        self.assertEqual(s.receive(b), "conflict")
        self.assertEqual(s.by_client_id["c1"].payload, {"v": 1})
        self.assertEqual(len(s.conflicts), 1)

    def test_duplicate_client_id_on_tablet_refused(self):
        t = offline.Tablet()
        q = offline.QueuedReport("c1", "R1", dt.date(2027, 1, 1), "Tour 1")
        t.create(q)
        with self.assertRaises(ValueError):
            t.create(q)


class SignatureSecurity(unittest.TestCase):
    def test_birthday_probability_known_values(self):
        n = 12 * 37 * 30 * 3  # rough upper size: 12 rigs, 37 months of 30 days, 3 tours
        p12 = sg.birthday_collision_probability(n, 12)
        self.assertLess(p12, 1e-8)
        self.assertGreater(sg.birthday_collision_probability(n, 6), p12)
        self.assertAlmostEqual(sg.birthday_collision_probability(2, 1), 1 - math.exp(-1 / 32), places=9)

    def test_more_characters_means_smaller_probability(self):
        self.assertGreater(sg.guess_probability(10), sg.guess_probability(12))
        self.assertEqual(sg.guess_probability(12, tries=2 ** 60), 1.0)

    def test_any_edit_changes_the_fingerprint(self):
        base = {"a": 1, "b": [1, 2, 3]}
        f = sg.fingerprint(base)
        for edit in ({"a": 2, "b": [1, 2, 3]}, {"a": 1, "b": [1, 2, 4]}, {"a": 1, "b": [1, 2, 3], "c": 0}):
            self.assertNotEqual(sg.fingerprint(edit), f)
        self.assertEqual(sg.fingerprint({"b": [1, 2, 3], "a": 1}), f)  # key order does not matter


class Volume(unittest.TestCase):
    def test_arithmetic(self):
        r = volume.report_rows(12, 10, 3, 20, 8)
        self.assertEqual(r["reports"], 360)
        self.assertEqual(r["total_rows"], 360 * 29)

    def test_negative_refused(self):
        with self.assertRaises(ValueError):
            volume.report_rows(12, -1, 3, 1, 1)


if __name__ == "__main__":
    unittest.main()
