"""Real-site tests for the owner-added modules: NPT, locked reports, spares, maintenance by hours, certificates.
UNVERIFIED until the Actions run page shows them."""
import datetime as dt
import json

import frappe
from frappe.tests import IntegrationTestCase

from rig_platform import api, jobs

RIG = "TEST-RIG-OWN"


def _rig():
    if not frappe.db.exists("Rig", RIG):
        frappe.get_doc({"doctype": "Rig", "rig_name": RIG, "current_status": "Operating"}).insert(ignore_permissions=True)


def _class(code, cls):
    if not frappe.db.exists("Code Class", {"code": code}):
        frappe.get_doc({"doctype": "Code Class", "code": code, "activity_class": cls}).insert(ignore_permissions=True)


def _signed_report(date, tour, acts, hours=8):
    d = f"{date} "
    doc = frappe.get_doc({
        "doctype": "Daily Report", "rig": RIG, "report_date": date, "tour": tour, "tour_start": d + "00:00:00", "tour_end": d + "12:00:00",
        "hours_contractor_dp": hours, "signed_by": "Administrator", "app_build": "test",
        "activities": [{"start_time": d + a[0], "end_time": d + a[1], "operation_code": a[2]} for a in acts],
    }).insert(ignore_permissions=True)
    doc.submit()
    return doc


class TestOwnerModules(IntegrationTestCase):
    def test_code_class_is_unique_per_code(self):
        _class(31, "Productive")
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({"doctype": "Code Class", "code": 31, "activity_class": "Down"}).insert(ignore_permissions=True)

    def test_npt_uses_the_owner_mapping_and_flags_unmapped(self):
        _rig(); _class(31, "Productive"); _class(32, "Down")
        _signed_report("2027-06-05", "Tour 1", [("00:00:00", "06:00:00", 31), ("06:00:00", "08:00:00", 32), ("08:00:00", "10:00:00", 33)])
        d = api.npt_summary()
        r = d["rigs"][RIG]
        self.assertEqual((r["Productive"], r["Down"], r["unmapped"]), (6.0, 2.0, 2.0))
        self.assertEqual((r["utilisation_pct"], r["npt_pct"], r["complete"]), (75.0, 25.0, False))

    def test_signed_report_is_locked_and_reopening_needs_a_reason(self):
        _rig()
        doc = _signed_report("2027-06-06", "Tour 2", [("00:00:00", "06:00:00", 31)])
        before = frappe.db.count("Version", {"ref_doctype": "Daily Report", "docname": doc.name})
        doc.tour = "Tour 3"
        with self.assertRaises(frappe.exceptions.UpdateAfterSubmitError):
            doc.save()
        doc.reload()
        with self.assertRaises(frappe.ValidationError):
            doc.cancel()
        doc.reload()
        doc.reopen_reason = "Wrong hours entered, found by the driller"
        doc.save()
        self.assertGreater(frappe.db.count("Version", {"ref_doctype": "Daily Report", "docname": doc.name}), before)
        doc.cancel()
        self.assertEqual(frappe.db.get_value("Daily Report", doc.name, "docstatus"), 2)

    def test_spares_maintenance_and_certificates(self):
        _rig()
        _signed_report("2027-06-08", "Tour 1", [("00:00:00", "06:00:00", 31)], hours=8)
        frappe.get_doc({"doctype": "Spare Part", "part_code": "TEST-PART-1", "on_hand": 1, "reorder_level": 2, "unit_cost": 50}).insert(ignore_permissions=True)
        frappe.get_doc({"doctype": "Maintenance Rule", "rig": RIG, "equipment": "TEST-PUMP", "interval_hours": 5, "last_service_date": "2027-06-01"}).insert(ignore_permissions=True)
        today = frappe.utils.getdate(frappe.utils.nowdate())
        frappe.get_doc({"doctype": "Crew Certificate", "person_name": "TEST-PERSON-EXP", "certificate_kind": "Well control", "expiry_date": str(today - dt.timedelta(days=3))}).insert(ignore_permissions=True)
        frappe.get_doc({"doctype": "Crew Certificate", "person_name": "TEST-PERSON-SOON", "certificate_kind": "RigPass", "expiry_date": str(today + dt.timedelta(days=10))}).insert(ignore_permissions=True)
        o = api.operations_overview()
        sp = next(x for x in o["spares"] if x["part_code"] == "TEST-PART-1")
        self.assertEqual((sp["low"], sp["value"]), (True, 50.0))
        mr = next(x for x in o["maintenance"] if x["equipment"] == "TEST-PUMP")
        self.assertEqual((mr["status"], mr["hours_since"] >= 8), ("due", True))
        cs = {c["person_name"]: c["status"] for c in o["certs"]}
        self.assertEqual((cs["TEST-PERSON-EXP"], cs["TEST-PERSON-SOON"]), ("expired", "expiring"))
        name = jobs.generate("Daily", dt.date(2027, 9, 1))
        s = json.loads(frappe.get_doc("Automation Report", name).summary)
        codes = {a["code"] for a in s["alerts"]}
        self.assertTrue({"spares_low", "maintenance_due", "certs_expired"} <= codes)
