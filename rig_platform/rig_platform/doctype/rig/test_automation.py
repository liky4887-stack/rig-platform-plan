"""Real-site tests of the scheduler jobs. UNVERIFIED until the Actions run page shows them."""
import datetime as dt
import json

import frappe
from frappe.tests import IntegrationTestCase

from rig_platform import api, jobs
from rig_platform.logic import permissions as P
from rig_platform.rig_platform.doctype.rig.test_roles import make_user
from rig_platform.setup.install import ensure_roles

SEEN = []


def capture(summary):
    SEEN.append(summary)


def _rig(name="TEST-RIG-AUTO"):
    if not frappe.db.exists("Rig", name):
        frappe.get_doc({"doctype": "Rig", "rig_name": name, "current_status": "Operating"}).insert(ignore_permissions=True)
    return name


class TestAutomation(IntegrationTestCase):
    def test_jobs_are_registered_with_the_scheduler(self):
        ev = frappe.get_hooks("scheduler_events", app_name="rig_platform")
        self.assertIn("rig_platform.jobs.daily", ev["daily"])
        self.assertIn("rig_platform.jobs.weekly", ev["weekly"])

    def test_daily_rollup_flags_missing_tours_and_is_idempotent(self):
        rig = _rig()
        name = jobs.generate("Daily", dt.date(2027, 7, 1))
        doc = frappe.get_doc("Automation Report", name)
        s = json.loads(doc.summary)
        self.assertEqual(str(doc.period_end), "2027-06-30")
        mine = [m for m in s["missing_reports"] if m["rig"] == rig]
        self.assertEqual(sorted(m["tour"] for m in mine), ["Tour 1", "Tour 2", "Tour 3"])
        self.assertIn("missing_reports", [a["code"] for a in s["alerts"]])
        self.assertEqual(jobs.generate("Daily", dt.date(2027, 7, 1)), name)
        self.assertEqual(frappe.db.count("Automation Report", {"report_type": "Daily", "period_end": "2027-06-30"}), 1)

    def test_weekly_rollup_covers_seven_days(self):
        rig = _rig()
        s = json.loads(frappe.get_doc("Automation Report", jobs.generate("Weekly", dt.date(2027, 7, 15))).summary)
        self.assertEqual((s["period_start"], s["period_end"]), ("2027-07-08", "2027-07-14"))
        self.assertEqual(len([m for m in s["missing_reports"] if m["rig"] == rig]), 21)

    def test_it_never_signs_or_approves(self):
        _rig()
        proposal = frappe.get_doc({"doctype": "Copilot Proposal", "proposal_text": "automation boundary test"}).insert(ignore_permissions=True)
        drafts = frappe.db.count("Daily Report", {"docstatus": 0})
        signed = frappe.db.count("Daily Report", {"docstatus": 1})
        jobs.generate("Daily", dt.date(2027, 7, 20))
        self.assertEqual(frappe.db.count("Daily Report", {"docstatus": 0}), drafts)
        self.assertEqual(frappe.db.count("Daily Report", {"docstatus": 1}), signed)
        self.assertEqual(frappe.db.get_value("Copilot Proposal", proposal.name, "status"), "Pending")

    def test_notifications_go_to_the_right_roles(self):
        _rig()
        ensure_roles()
        approver, company, viewer = make_user(P.APPROVER), make_user(P.COMPANY_MAN), make_user(P.VIEWER)
        name = jobs.generate("Daily", dt.date(2027, 8, 2))
        got = lambda u: frappe.db.count("Notification Log", {"for_user": u, "document_type": "Automation Report", "document_name": name})
        self.assertEqual((got(approver), got(company), got(viewer)), (1, 1, 0))
        jobs.generate("Daily", dt.date(2027, 8, 2))  # regenerated: no second notification
        self.assertEqual(got(approver), 1)

    def test_observer_hook_gets_a_copy_and_a_failing_observer_does_not_block(self):
        from unittest import mock

        _rig()
        real = frappe.get_hooks

        def fake(hook=None, *a, **k):
            if hook == "rig_platform_rollup_observers":
                return ["rig_platform.rig_platform.doctype.rig.test_automation.capture", "rig_platform.no_such_module.nope"]
            return real(hook, *a, **k)

        SEEN.clear()
        with mock.patch("frappe.get_hooks", side_effect=fake):
            jobs.generate("Daily", dt.date(2027, 8, 10))
        self.assertEqual(len(SEEN), 1)
        self.assertEqual(SEEN[0]["period_end"], "2027-08-09")

    def test_overview_and_run_permissions(self):
        ensure_roles()
        jobs.generate("Daily", dt.date(2027, 8, 20))
        frappe.set_user(make_user(P.VIEWER))
        try:
            d = api.automation_overview()
            self.assertFalse(d["can_run"])
            self.assertIsNotNone(d["daily"])
            with self.assertRaises(frappe.PermissionError):
                api.run_rollup("Daily")
        finally:
            frappe.set_user("Administrator")
        frappe.set_user(make_user(P.APPROVER))
        try:
            self.assertTrue(api.automation_overview()["can_run"])
            self.assertTrue(api.run_rollup("Weekly")["name"])
        finally:
            frappe.set_user("Administrator")

    def test_roles_cannot_create_or_edit_a_roll_up(self):
        ensure_roles()
        frappe.set_user(make_user(P.APPROVER))
        try:
            self.assertFalse(frappe.has_permission("Automation Report", "create"))
            self.assertFalse(frappe.has_permission("Automation Report", "write"))
        finally:
            frappe.set_user("Administrator")
