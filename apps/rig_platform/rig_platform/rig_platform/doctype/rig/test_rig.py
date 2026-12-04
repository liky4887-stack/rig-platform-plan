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
