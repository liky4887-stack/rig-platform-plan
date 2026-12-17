"""Native database tests for the animated frontend. Rows are test-only fixtures."""
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from rig_platform import animated_rigs as views


class TestAnimatedRigRead(IntegrationTestCase):
    def test_real_queries_respect_rig_scope_and_never_invent_stock(self):
        suffix = uuid4().hex[:8]
        created = []
        previous = frappe.session.user
        try:
            frappe.set_user("Administrator")
            frappe.db.savepoint("rig_animated_view_test")
            def create(doctype, **fields):
                d = frappe.get_doc({"doctype": doctype, **fields}).insert()
                created.append(d.name)
                return d
            first = create("Rig", rig_name=f"TEST-FIRST-{suffix}", current_status="Idle")
            second = create("Rig", rig_name=f"TEST-SECOND-{suffix}", current_status="Idle")
            doc = create("Controlled Document", title=f"TEST manual {suffix}", rig=first.name, doc_kind="Procedure", revision="1")
            spare = create("Spare Part", part_code=f"TEST-PART-{suffix}", rig=first.name, on_hand=4.5)
            create("Spare Part", part_code=f"TEST-OTHER-{suffix}", rig=second.name, on_hand=99)
            rule = create("Maintenance Rule", rig=first.name, equipment="TEST rig pump", interval_hours=150, last_service_date="2026-12-01")
            with patch.dict(frappe.conf, {"rig_animated_preview": True}):
                rigs = views.fleet()["rows"]
                self.assertIn(first.name, {row["name"] for row in rigs})
                result = views.record(first.name)
                self.assertEqual([r["name"] for r in result["documents"]["rows"]], [doc.name])
                self.assertEqual([r["name"] for r in result["spares"]["rows"]], [spare.name])
                self.assertEqual(result["spares"]["rows"][0]["on_hand"], 4.5)
                self.assertEqual(result["spares"]["rows"][0]["quantity_source"], "rig_spare_record")
                self.assertIn(str(rule.name), {str(r["name"]) for r in result["maintenance"]["rows"]})
                self.assertFalse(result["movements"]["rows"])
                self.assertFalse(views.record(second.name)["documents"]["rows"])
                frappe.set_user("Guest")
                with self.assertRaises(frappe.PermissionError):
                    views.record(first.name)
                with self.assertRaises(frappe.PermissionError):
                    views.frame("000.webp")
        finally:
            frappe.set_user("Administrator")
            frappe.db.rollback(save_point="rig_animated_view_test")
            frappe.set_user(previous)
