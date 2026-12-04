import csv
import glob
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "apps" / "rig_platform" / "rig_platform"


def labels():
    out = set()
    for p in glob.glob(str(ROOT / "rig_platform" / "doctype" / "*" / "*.json")):
        d = json.load(open(p, encoding="utf-8"))
        out.add(d["name"])
        for f in d["fields"]:
            out.add(f["label"])
            if f["fieldtype"] == "Select":
                out.update(f["options"].split("\n"))
    return out


class TranslationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(ROOT / "translations" / "ar.csv", encoding="utf-8", newline="") as f:
            cls.rows = list(csv.reader(f))
        cls.tr = dict(cls.rows)

    def test_every_doctype_label_and_option_is_translated(self):
        self.assertEqual(sorted(labels() - set(self.tr)), [])

    def test_every_translation_is_arabic_and_two_columns(self):
        for row in self.rows:
            self.assertEqual(len(row), 2, row)
            self.assertRegex(row[1], r"[\u0600-\u06FF]", row)
            self.assertNotIn("\u2014", row[1])

    def test_roles_are_translated(self):
        from rig_platform.logic.permissions import ROLES
        for r in ROLES:
            self.assertIn(r, self.tr)

    def test_no_duplicate_sources(self):
        keys = [r[0] for r in self.rows]
        self.assertEqual(len(keys), len(set(keys)))


if __name__ == "__main__":
    unittest.main()
