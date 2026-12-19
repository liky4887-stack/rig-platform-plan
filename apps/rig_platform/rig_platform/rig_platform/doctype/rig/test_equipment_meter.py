"""Exercise the actual DocType, submitted ERPNext Asset, role and report path."""
import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from rig_platform import data
from rig_platform.logic.ops import maintenance_status
from rig_platform.setup.maintenance_demo import DEMO_APPROVER, DEMO_REQUESTER, seed_maintenance
from rig_platform.rig_platform.doctype.rig.test_maintenance import as_user


class TestEquipmentMeter(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with as_user("Administrator"):
            cls.fixture = seed_maintenance("CI-METER-RIG", "METER")

    def setUp(self):
        super().setUp()
        frappe.db.savepoint("rig_meter_case")
        self.addCleanup(frappe.db.rollback, save_point="rig_meter_case")

    def _rule(self):
        return frappe.get_doc("Maintenance Rule", self.fixture["maintenance_rule"])

    def _enable(self):
        rule = self._rule()
        rule.update({"last_service_date": add_days(nowdate(), -2), "interval_hours": 100, "use_equipment_meter": 1})
        rule.save()
        return rule

    def _reading(self, day, hours, **values):
        return frappe.get_doc({"doctype": "Rig Meter Reading", "maintenance_rule": self.fixture["maintenance_rule"],
                               "reading_date": day, "meter_hours": hours, "evidence_note": "CI-only pump test", **values})

    def _status(self):
        return next(row for row in maintenance_status(data.maintenance_rules()) if str(row["name"]) == self.fixture["maintenance_rule"])

    def test_opt_in_requires_baseline_and_only_counts_asset_meter(self):
        self.assertEqual(self._status()["hours_source"], "signed_shift_proxy")
        rule = self._enable()
        self.assertEqual((self._status()["hours_source"], self._status()["status"]), ("equipment_meter", "unknown"))
        with as_user(DEMO_REQUESTER):
            with self.assertRaisesRegex(frappe.ValidationError, "before adding later readings"):
                self._reading(nowdate(), 1010).insert()
            first = self._reading(rule.last_service_date, 1000).insert()
            latest = self._reading(nowdate(), 1101).insert()
            self.assertEqual((first.rig, latest.asset), (rule.rig, rule.asset))
        self.assertEqual((self._status()["status"], self._status()["hours_since"]), ("due", 101))
        rule.last_service_date = nowdate()
        rule.save()
        self.assertEqual(self._status()["hours_since"], 0)

    def test_native_permissions_and_counter_history(self):
        rule = self._enable()
        with as_user(DEMO_APPROVER), self.assertRaises(frappe.PermissionError):
            self._reading(rule.last_service_date, 50).insert()
        with as_user(DEMO_REQUESTER):
            reading = self._reading(rule.last_service_date, 50).insert()
            for day, value in ((rule.last_service_date, 51), (nowdate(), 49)):
                with self.assertRaisesRegex(frappe.ValidationError, "does not go backwards"):
                    self._reading(day, value).insert()
        reading.evidence_note = "cannot overwrite the original"
        with self.assertRaisesRegex(frappe.ValidationError, "cannot be edited"):
            reading.save(ignore_permissions=True)
        with self.assertRaisesRegex(frappe.ValidationError, "cannot be deleted"):
            frappe.delete_doc("Rig Meter Reading", reading.name, ignore_permissions=True)
        rule.use_equipment_meter = 0
        with self.assertRaisesRegex(frappe.ValidationError, "Keep its rig"):
            rule.save()

    def test_cannot_use_meter_without_rig_company_match(self):
        rule = self._rule()
        frappe.db.set_value("Rig", rule.rig, "maintenance_company", None)
        rule.use_equipment_meter = 1
        with self.assertRaisesRegex(frappe.ValidationError, "maintenance company"):
            rule.save()
