import json
import unittest
import xml.etree.ElementTree as ET

from rig_platform.logic import export as x
from rig_platform.logic import rollup


class ExportTests(unittest.TestCase):
    def test_csv_bom_and_formula_guard(self):
        t = x.to_csv(["a", "b"], [{"a": "=1+1", "b": "مرحبا"}, {"a": None, "b": "-x"}])
        self.assertTrue(t.startswith("\ufeffa,b\r\n"))
        self.assertIn("'=1+1,مرحبا", t)
        self.assertIn(",'-x", t)

    def test_xml_is_well_formed_with_mapped_paths(self):
        rep = {"report_date": "2027-05-02", "tour": "Tour 1", "rig": "R<1>", "activities": [{"start_time": "2027-05-02 00:00:00", "end_time": "2027-05-02 06:30:00", "operation_code": 2, "remarks": "a & b <c>"}]}
        root = ET.fromstring(x.ddr_xml(rep))
        ns = {"w": x.NS_WITSML}
        act = root.find("w:tourReport/w:activity", ns)
        self.assertEqual(act.find("w:iadcOpsCode", ns).text, "2")
        self.assertEqual(act.find("w:duration", ns).text, "6.5")
        self.assertEqual(act.find("w:dTimStart", ns).text, "2027-05-02T00:00:00.000Z")
        self.assertEqual(act.find("w:remark", ns).text, "a & b <c>")
        self.assertEqual(root.find("w:tourReport/w:rigName", ns).text, "R<1>")

    def test_every_rollup_alert_code_has_a_label(self):
        src = open("apps/rig_platform/rig_platform/logic/rollup.py", encoding="utf-8").read()
        import re
        for code in re.findall(r'alert\("([a-z_]+)"', src):
            self.assertIn(code, x.ALERT_LABELS, code)

    def test_pack_escapes_and_shows_not_computed(self):
        h = x.pack_html({"alerts": [{"code": "spares_low", "count": 2, "severity": "medium"}], "period_start": "2027-05-03", "period_end": "2027-05-09", "as_of": "2027-05-10", "boundary": "<b>no sign</b>", "billing": {"amount_complete": False, "total_hours": 5, "rows_without_rate": 1}})
        self.assertIn("&lt;b&gt;no sign", h)
        self.assertIn("not computed", h)
        self.assertIn("Spare parts at or under reorder level", h)
