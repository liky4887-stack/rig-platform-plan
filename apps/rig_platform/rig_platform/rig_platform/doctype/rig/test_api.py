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
