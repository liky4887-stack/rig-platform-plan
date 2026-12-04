import datetime as dt
import unittest

from rig_platform.logic import docs, witsml
from rig_platform.logic import permissions as P

LOG = """<?xml version="1.0"?>
<logs xmlns="http://www.witsml.org/schemas/1series" version="1.4.1.1">
 <log uidWell="w1" uidWellbore="b1" uid="l1">
  <name>Surface log</name>
  <nullValue>-999.25</nullValue>
  <logData>
   <mnemonicList>DEPTH,HKLD,TIME</mnemonicList>
   <unitList>m,kN,s</unitList>
   <data>100.0,200.5,2027-05-01T00:00:00Z</data>
   <data>101.5,-999.25,2027-05-01T00:00:10Z</data>
   <data>103.0,210,</data>
  </logData>
 </log>
</logs>"""


class WitsmlTests(unittest.TestCase):
    def test_curve_summary(self):
        r = witsml.summarize(LOG)["logs"][0]
        self.assertEqual((r["name"], r["rows"]), ("Surface log", 3))
        d, k, t = r["curves"]
        self.assertEqual((d["mnemonic"], d["unit"], d["count"], d["min"], d["max"], d["last"]), ("DEPTH", "m", 3, 100.0, 103.0, 103.0))
        self.assertEqual((k["count"], k["min"], k["max"], k["last"]), (2, 200.5, 210.0, 210.0))  # null value skipped
        self.assertEqual((t["count"], t["numeric"], t["min"]), (2, 0, None))  # text curve: counted, no numbers invented

    def test_refusals(self):
        for text, code in (("", "empty"), ("<a>", "bad_xml"), ("<a/>", "no_log"), ('<!DOCTYPE x [<!ENTITY a "b">]><logs><log/></logs>', "doctype_refused"), ("x" * (witsml.MAX_BYTES + 1), "too_big")):
            with self.assertRaises(witsml.WitsmlError) as c:
                witsml.summarize(text)
            self.assertEqual(str(c.exception), code)

    def test_custom_delimiter_and_no_namespace(self):
        r = witsml.summarize("<logs><log><dataDelimiter>;</dataDelimiter><logData><mnemonicList>A;B</mnemonicList><data>1;2</data></logData></log></logs>")
        self.assertEqual([c["last"] for c in r["logs"][0]["curves"]], [1.0, 2.0])


class DocsTests(unittest.TestCase):
    T = dt.date(2027, 5, 1)

    def test_status(self):
        self.assertEqual(docs.status(None, self.T), {"status": "no_expiry", "days_left": None})
        self.assertEqual(docs.status("2027-04-30", self.T)["status"], "expired")
        self.assertEqual(docs.status("2027-05-31", self.T)["status"], "expiring")
        self.assertEqual(docs.status("2027-06-01", self.T)["status"], "valid")

    ROWS = [{"name": "1", "title": "B", "doc_kind": "Procedure", "revision": "A", "valid_until": None, "client_visible": 1},
            {"name": "2", "title": "A", "doc_kind": "Procedure", "revision": "A", "valid_until": "2027-04-01", "client_visible": 0, "document_file": "/f"}]

    def test_order_and_client_filter(self):
        self.assertEqual([x["name"] for x in docs.overview(self.ROWS, self.T)], ["2", "1"])
        c = docs.overview(self.ROWS, self.T, client_only=True)
        self.assertEqual([x["name"] for x in c], ["1"])
        self.assertNotIn("client_visible", c[0])


class ClientRoleTests(unittest.TestCase):
    def test_client_only_and_home(self):
        self.assertTrue(P.is_client_only(["Rig Client"]))
        self.assertFalse(P.is_client_only(["Rig Client", "Rig Viewer"]))
        self.assertFalse(P.is_client_only(["Rig Client", "System Manager"]))
        self.assertEqual(P.home_page(["Rig Client"]), "documents")

    def test_client_reads_only_controlled_documents(self):
        hits = [d for d in P.MATRIX if any(r["role"] == P.CLIENT for r in P.permission_rows(d))]
        self.assertEqual(hits, ["Controlled Document"])
        row = [r for r in P.permission_rows("Controlled Document") if r["role"] == P.CLIENT][0]
        self.assertEqual({k for k, v in row.items() if v == 1}, {"read"})
        self.assertTrue(P.client_may_read_document({"client_visible": 1}))
        self.assertFalse(P.client_may_read_document({"client_visible": 0}))


class PhotoRuleTests(unittest.TestCase):
    JPG = b"\xff\xd8\xff\xe0" + b"0" * 100

    def test_rules(self):
        from rig_platform.logic import photos as ph
        self.assertEqual(ph.check("tab-abc-1", 0, self.JPG, []), "ok")
        self.assertEqual(ph.check("tab-abc-1", 0, self.JPG, ["tab-abc-1-0.jpg"]), "duplicate")  # a resend is harmless
        self.assertEqual(ph.check("tab-abc-1", 5, self.JPG, []), "bad_slot")
        self.assertEqual(ph.check("tab-abc-1", "x", self.JPG, []), "bad_slot")
        self.assertEqual(ph.check("../etc", 0, self.JPG, []), "bad_client")
        self.assertEqual(ph.check("tab-abc-1", 0, b"GIF89a", []), "not_jpeg")
        self.assertEqual(ph.check("tab-abc-1", 0, self.JPG + b"0" * ph.MAX_BYTES, []), "too_big")
        self.assertEqual(ph.check("tab-abc-1", 4, self.JPG, [f"tab-abc-1-{i}.jpg" for i in range(4)] + ["other.jpg"]), "too_many")
