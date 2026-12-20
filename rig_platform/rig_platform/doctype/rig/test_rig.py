"""Real-site tests. UNVERIFIED until the Actions run page shows them passing."""
import frappe
from frappe.tests import IntegrationTestCase


class TestRigPlatform(IntegrationTestCase):
    def _rig(self, name="TEST-RIG-1"):
        if frappe.db.exists("Rig", name):
            return frappe.get_doc("Rig", name)
        return frappe.get_doc({"doctype": "Rig", "rig_name": name, "current_status": "Idle"}).insert()

    def test_status_change_updates_rig(self):
        rig = self._rig()
        frappe.get_doc({"doctype": "Rig Status Change", "rig": rig.name, "status": "Operating", "changed_at": "2027-05-01 08:00:00"}).insert()
        self.assertEqual(frappe.db.get_value("Rig", rig.name, "current_status"), "Operating")

    def test_bad_status_is_refused(self):
        rig = self._rig()
        with self.assertRaises(Exception):
            frappe.get_doc({"doctype": "Rig Status Change", "rig": rig.name, "status": "Retired", "changed_at": "2027-05-01 08:00:00"}).insert()

    def test_daily_report_fingerprint_on_submit(self):
        rig = self._rig()
        doc = frappe.get_doc({
            "doctype": "Daily Report", "rig": rig.name, "report_date": "2027-05-01", "tour": "Tour 1",
            "tour_start": "2027-05-01 00:00:00", "tour_end": "2027-05-01 12:00:00",
            "hours_contractor_dp": 5, "hours_operator_dp": 3, "hours_without_dp": 2, "hours_standby": 1,
            "signed_by": "Administrator", "app_build": "ci",
            "activities": [{"start_time": "2027-05-01 00:00:00", "end_time": "2027-05-01 06:00:00", "operation_code": 2}],
            "crew": [{"crew_position": "Driller", "crew_name": "Test Person", "hours": 12}],
        }).insert()
        self.assertEqual(doc.total_daywork, 11)
        doc.submit()
        self.assertGreaterEqual(len(doc.fingerprint), 12)

    def test_overlapping_time_log_is_refused(self):
        rig = self._rig()
        with self.assertRaises(Exception):
            frappe.get_doc({
                "doctype": "Daily Report", "rig": rig.name, "report_date": "2027-05-02", "tour": "Tour 1",
                "tour_start": "2027-05-02 00:00:00", "tour_end": "2027-05-02 12:00:00",
                "activities": [
                    {"start_time": "2027-05-02 00:00:00", "end_time": "2027-05-02 07:00:00", "operation_code": 2},
                    {"start_time": "2027-05-02 06:00:00", "end_time": "2027-05-02 08:00:00", "operation_code": 2},
                ],
            }).insert()

    def test_self_approval_is_blocked(self):
        p = frappe.get_doc({"doctype": "Copilot Proposal", "proposal_text": "x", "ai_drafted": 0}).insert()
        self.assertEqual(p.status, "Pending")
        p.status = "Approved"
        with self.assertRaises(frappe.PermissionError):
            p.save()


class TestRigPlatformMore(IntegrationTestCase):
    def test_rate_tier_has_no_invented_rate(self):
        t = frappe.get_doc({"doctype": "Rate Tier", "tier_name": "TEST-TIER"}).insert()
        self.assertFalse(t.rate)

    def test_negative_hours_refused(self):
        with self.assertRaises(Exception):
            frappe.get_doc({"doctype": "Rig Hours Entry", "hours": -1, "entry_date": "2027-05-01"}).insert()

    def test_latest_status_wins(self):
        frappe.get_doc({"doctype": "Rig", "rig_name": "TEST-RIG-2", "current_status": "Idle"}).insert()
        for status, when in (("Being prepared", "2027-05-01 08:00:00"), ("Operating", "2027-05-03 08:00:00")):
            frappe.get_doc({"doctype": "Rig Status Change", "rig": "TEST-RIG-2", "status": status, "changed_at": when}).insert()
        self.assertEqual(frappe.db.get_value("Rig", "TEST-RIG-2", "current_status"), "Operating")

    def test_rig_bad_status_refused(self):
        with self.assertRaises(Exception):
            frappe.get_doc({"doctype": "Rig", "rig_name": "TEST-RIG-3", "current_status": "Retired"}).insert()

    def test_daily_report_needs_signer_to_submit(self):
        frappe.get_doc({"doctype": "Rig", "rig_name": "TEST-RIG-4", "current_status": "Idle"}).insert()
        doc = frappe.get_doc({"doctype": "Daily Report", "rig": "TEST-RIG-4", "report_date": "2027-05-04", "tour": "Tour 1",
                              "tour_start": "2027-05-04 00:00:00", "tour_end": "2027-05-04 12:00:00"}).insert()
        with self.assertRaises(Exception):
            doc.submit()

    def test_fingerprint_changes_with_content(self):
        frappe.get_doc({"doctype": "Rig", "rig_name": "TEST-RIG-5", "current_status": "Idle"}).insert()
        prints = []
        for hrs in (5, 6):
            doc = frappe.get_doc({"doctype": "Daily Report", "rig": "TEST-RIG-5", "report_date": "2027-05-05", "tour": "Tour 1",
                                  "tour_start": "2027-05-05 00:00:00", "tour_end": "2027-05-05 12:00:00", "hours_standby": hrs, "app_build": "ci",
                                  "signed_by": "Administrator"}).insert()
            doc.submit()
            prints.append(doc.fingerprint)
        self.assertNotEqual(prints[0], prints[1])

    def test_bad_tour_refused(self):
        frappe.get_doc({"doctype": "Rig", "rig_name": "TEST-RIG-6", "current_status": "Idle"}).insert()
        with self.assertRaises(Exception):
            frappe.get_doc({"doctype": "Daily Report", "rig": "TEST-RIG-6", "report_date": "2027-05-06", "tour": "Tour 9",
                            "tour_start": "2027-05-06 00:00:00", "tour_end": "2027-05-06 12:00:00"}).insert()

    def test_iadc_main_codes_are_imported_once(self):
        from rig_platform.setup.iadc import import_main_codes

        import_main_codes()
        self.assertEqual(frappe.db.count("IADC Code"), 34)
        self.assertEqual(import_main_codes(), 0)
        self.assertEqual(frappe.db.get_value("IADC Code", "24", "title"), "NON-PRODUCTIVE TIME")

    def test_requester_is_stamped_by_server(self):
        p = frappe.get_doc({"doctype": "Copilot Proposal", "proposal_text": "y", "requester": "Guest"}).insert()
        self.assertEqual(p.requester, frappe.session.user)

    def test_ai_drafted_proposal_needs_sources(self):
        with self.assertRaises(Exception):
            frappe.get_doc({"doctype": "Copilot Proposal", "proposal_text": "z", "ai_drafted": 1}).insert()

    def test_submit_without_app_build_is_refused(self):
        frappe.get_doc({"doctype": "Rig", "rig_name": "TEST-RIG-7", "current_status": "Idle"}).insert()
        doc = frappe.get_doc({"doctype": "Daily Report", "rig": "TEST-RIG-7", "report_date": "2027-05-07", "tour": "Tour 1",
                              "tour_start": "2027-05-07 00:00:00", "tour_end": "2027-05-07 12:00:00", "signed_by": "Administrator"}).insert()
        with self.assertRaises(Exception):
            doc.submit()  # review L132: the app build that signed each report is logged
