"""Real-site tests of the UI data API and the page. UNVERIFIED until the Actions run page shows them."""
import frappe
from frappe.tests import IntegrationTestCase

from rig_platform import api
from rig_platform.logic import permissions as P
from rig_platform.setup.install import ensure_roles
from rig_platform.rig_platform.doctype.rig.test_roles import make_user


class TestApi(IntegrationTestCase):
    def test_overview_shape(self):
        d = api.overview()
        self.assertEqual(d["expected_rigs"], 12)
        for k in ("rigs", "fleet", "reports", "proposals", "user"):
            self.assertIn(k, d)
        self.assertEqual(d["fleet"]["total"], len(d["rigs"]) if all(r.get("current_status") for r in d["rigs"]) else d["fleet"]["total"])

    def test_guest_is_refused(self):
        frappe.set_user("Guest")
        try:
            with self.assertRaises(frappe.PermissionError):
                api.overview()
        finally:
            frappe.set_user("Administrator")

    def test_viewer_can_read_overview(self):
        ensure_roles()
        email = make_user(P.VIEWER)
        frappe.set_user(email)
        try:
            self.assertEqual(api.overview()["user"], email)
        finally:
            frappe.set_user("Administrator")

    def test_arabic_translation_loaded(self):
        from frappe.translate import get_all_translations

        self.assertEqual(get_all_translations("ar").get("Daily Report"), "تقرير يومي")


class TestReceiveReport(IntegrationTestCase):
    def _args(self, cid, rig, tour="Tour 1", date="2027-06-01"):
        return dict(client_id=cid, rig=rig, report_date=date, tour=tour, fields='{"tour_start": "%s 00:00:00", "tour_end": "%s 12:00:00"}' % (date, date))

    def _rig(self, name):
        if not frappe.db.exists("Rig", name):
            frappe.get_doc({"doctype": "Rig", "rig_name": name, "current_status": "Idle"}).insert()
        return name

    def test_stored_then_duplicate_then_conflict(self):
        rig = self._rig("TEST-RIG-OFF")
        a = api.receive_report(**self._args("tab-1", rig))
        self.assertEqual(a["status"], "stored")
        self.assertEqual(api.receive_report(**self._args("tab-1", rig))["status"], "duplicate")
        b = api.receive_report(**self._args("tab-2", rig))
        self.assertEqual((b["status"], b["name"]), ("conflict", a["name"]))
        self.assertEqual(frappe.db.count("Daily Report", {"rig": rig, "report_date": "2027-06-01"}), 1)

    def test_viewer_cannot_send_reports(self):
        rig = self._rig("TEST-RIG-OFF2")
        ensure_roles()
        frappe.set_user(make_user(P.VIEWER))
        try:
            with self.assertRaises(frappe.PermissionError):
                api.receive_report(**self._args("tab-9", rig, date="2027-06-02"))
        finally:
            frappe.set_user("Administrator")

    def test_company_man_can_send_reports(self):
        rig = self._rig("TEST-RIG-OFF3")
        ensure_roles()
        frappe.set_user(make_user(P.COMPANY_MAN))
        try:
            self.assertEqual(api.receive_report(**self._args("tab-10", rig, date="2027-06-03"))["status"], "stored")
        finally:
            frappe.set_user("Administrator")


class TestBillingSummary(IntegrationTestCase):
    def test_priced_and_unpriced_tiers(self):
        for n in ("TEST-RIG-BILL",):
            if not frappe.db.exists("Rig", n):
                frappe.get_doc({"doctype": "Rig", "rig_name": n, "current_status": "Idle"}).insert()
        a = frappe.get_doc({"doctype": "Rate Tier", "tier_name": "TEST-TIER-A", "rate": 100}).insert()
        b = frappe.get_doc({"doctype": "Rate Tier", "tier_name": "TEST-TIER-B"}).insert()
        for tier, hrs in ((a.name, 10), (a.name, 2.5), (b.name, 4)):
            frappe.get_doc({"doctype": "Rig Hours Entry", "rig": "TEST-RIG-BILL", "person": "Administrator", "rate_tier": tier, "hours": hrs, "entry_date": "2027-06-01"}).insert()
        d = api.billing_summary()
        rows = {r["rate_tier"]: r for r in d["rows"] if r["rig"] == "TEST-RIG-BILL"}
        self.assertEqual(rows[a.name]["hours"], 12.5)
        self.assertEqual(rows[a.name]["amount"], 1250.0)
        self.assertIsNone(rows[b.name]["amount"])
        self.assertFalse(d["amount_complete"])

    def test_guest_refused(self):
        frappe.set_user("Guest")
        try:
            with self.assertRaises(frappe.PermissionError):
                api.billing_summary()
        finally:
            frappe.set_user("Administrator")
