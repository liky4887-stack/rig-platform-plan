import unittest

from rig_platform.logic.meter import counter, measured_hours
from rig_platform.logic.ops import maintenance_status
from rig_platform.logic.permissions import permission_rows


class EquipmentMeterTests(unittest.TestCase):
    def test_cumulative_delta_is_decimal_and_can_be_zero(self):
        self.assertEqual(measured_hours("900012344.14", "900012344.20"), 0.06)
        self.assertEqual(measured_hours(0, 0), 0)

    def test_invalid_counter_values(self):
        for value in (-1, "1.001", "NaN", "inf", "1000000000", "", None, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                counter(value)

    def test_missing_reading_or_backward_value_is_not_zero(self):
        for baseline, latest in ((None, 100), (100, None), (100, 99)):
            with self.subTest(baseline=baseline, latest=latest):
                result = maintenance_status([{"interval_hours": 100, "hours_since": measured_hours(baseline, latest)}])[0]
                self.assertEqual((result["status"], result["pct"]), ("unknown", None))

    def test_status_thresholds_use_measured_delta(self):
        for usage, status in ((89.99, "ok"), (90, "soon"), (100, "due")):
            r = maintenance_status([{"interval_hours": 100, "hours_since": measured_hours(0, usage)}])[0]
            self.assertEqual(r["status"], status)

    def test_append_only_roles(self):
        rows = permission_rows("Rig Meter Reading")
        self.assertEqual({r["role"] for r in rows if r.get("create")}, {"System Manager", "Rig Company Man"})
        self.assertNotIn("Rig Client", {row["role"] for row in rows})
        self.assertTrue(all(not (r.get("write") or r.get("delete") or r.get("export")) for r in rows))
