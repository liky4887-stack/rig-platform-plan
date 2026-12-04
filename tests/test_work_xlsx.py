import io
import unittest
import xml.etree.ElementTree as ET
import zipfile

from rig_platform.logic import export, work, xlsx

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


class XlsxTests(unittest.TestCase):
    def test_package_reads_back(self):
        data = xlsx.build(["a", "b", "c"], [{"a": "=1+1", "b": 2.5, "c": "مرحبا <x>"}, {"a": None, "b": 3, "c": ""}])
        z = zipfile.ZipFile(io.BytesIO(data))
        for n in z.namelist():
            ET.fromstring(z.read(n))  # every part is well-formed XML
        sh = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        rows = sh.findall(".//m:row", NS)
        self.assertEqual(len(rows), 3)
        c = {x.get("r"): x for x in rows[1]}
        self.assertEqual(c["A2"].get("t"), "inlineStr")  # a leading = is text, never a formula
        self.assertEqual(c["A2"].find(".//m:t", NS).text, "=1+1")
        self.assertEqual(c["B2"].find("m:v", NS).text, "2.5")
        self.assertEqual(c["C2"].find(".//m:t", NS).text, "مرحبا <x>")
        self.assertEqual(sh.find(".//m:sheetView", NS).get("rightToLeft"), "1")

    def test_column_letters(self):
        self.assertEqual([xlsx._col(i) for i in (0, 25, 26, 27, 701, 702)], ["A", "Z", "AA", "AB", "ZZ", "AAA"])


S = {"as_of": "2027-05-10", "alerts": [
    {"code": "missing_reports", "severity": "high", "count": 3, "roles": ["Rig Company Man", "Rig Approver"]},
    {"code": "items_overdue", "severity": "high", "count": 2, "roles": ["Rig Approver"]},
    {"code": "proposals_pending", "severity": "info", "count": 1, "roles": ["Rig Approver"]},
    {"code": "spares_low", "severity": "medium", "count": 1, "roles": ["Rig Company Man", "Rig Approver"]}],
    "missing_reports": [{"rig": "R", "date": "d", "tour": "Tour 1"}] * 15, "unsigned_drafts": [{"rig": "R", "date": "d", "tour": "Tour 1", "age_days": 2}],
    "overdue_items": [{"id": "D1", "title": "t", "due": "2027-01-01"}], "proposals_pending": 1}


class WorkTests(unittest.TestCase):
    def test_company_man_sees_own_alerts_and_missing(self):
        w = work.select(S, ["Rig Company Man"])
        self.assertEqual([a["code"] for a in w["alerts"]], ["missing_reports", "spares_low"])
        self.assertEqual((len(w["missing"]), w["missing_total"]), (10, 15))
        self.assertNotIn("overdue", w)

    def test_approver_sees_overdue_not_missing_rows(self):
        w = work.select(S, ["Rig Approver"])
        self.assertEqual([a["code"] for a in w["alerts"]][:2], ["items_overdue", "missing_reports"])
        self.assertIn("overdue", w)
        self.assertNotIn("missing", w)

    def test_viewer_sees_everything_read_only(self):
        w = work.select(S, ["Rig Viewer"])
        self.assertEqual((w["role"], len(w["alerts"])), ("viewer", 4))
        self.assertIn("missing", w)
        self.assertIn("overdue", w)


class PackRecipientTests(unittest.TestCase):
    def test_recipients(self):
        u = [{"email": "b@x.com", "enabled": 1}, {"email": "a@x.com", "enabled": 1}, {"email": "b@x.com", "enabled": 1}, {"email": "off@x.com", "enabled": 0}, {"email": None, "enabled": 1}, {"email": "bad", "enabled": 1}]
        self.assertEqual(export.pack_recipients(u), ["a@x.com", "b@x.com"])


class AdminResolution(unittest.TestCase):
    def test_admin_roles_get_the_read_only_full_view(self):
        for roles in (["Administrator", "Rig Approver", "Rig Company Man"], ["System Manager"], ["System Manager", "Rig Approver"], ["Rig Approver", "System Manager", "Rig Company Man"]):
            w = work.select(S, roles)
            self.assertEqual(w["role"], "viewer", roles)
            self.assertEqual(len(w["alerts"]), len(S["alerts"]), roles)

    def test_order_of_roles_does_not_change_the_result(self):
        a = work.select(S, ["System Manager", "Rig Approver"])
        b = work.select(S, ["Rig Approver", "System Manager"])
        self.assertEqual(a, b)
