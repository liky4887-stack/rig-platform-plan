import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "apps" / "rig_platform"))
from rig_platform.logic import witsml  # noqa: E402


class MapTests(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "data" / "synthetic" / "witsml-synthetic-sample.xml").read_text()
        self.s = witsml.summarize(self.text)

    def test_mapped_values_from_synthetic_sample(self):
        m = {r["platform_field"]: r for r in witsml.apply_map(self.s, {"Depth": "depth", "Hook load": "HKLD"})}
        self.assertEqual((m["Depth"]["min"], m["Depth"]["max"], m["Depth"]["last"]), (100, 102, 102))
        self.assertEqual(m["Hook load"]["unit"], "kN")

    def test_missing_curve_is_not_found_not_guessed(self):
        r = witsml.apply_map(self.s, {"Pump pressure": "SPP"})[0]
        self.assertFalse(r["found"])
        self.assertIsNone(r["last"])

    def test_sample_is_labeled_synthetic(self):
        self.assertIn("SYNTHETIC", self.text)
