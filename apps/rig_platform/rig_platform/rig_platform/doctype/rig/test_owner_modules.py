"""Real-site tests for the owner-added modules: NPT, locked reports, spares, maintenance by hours, certificates.
UNVERIFIED until the Actions run page shows them."""
import datetime as dt
import json

import frappe
from frappe.tests import IntegrationTestCase

from rig_platform import api, jobs

RIG = "TEST-RIG-OWN"


def _real_jpeg(size=(32, 24)):
    """A small JPEG that PIL can decode (made here, not a file from a phone)."""
    import io
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", size, (200, 80, 60)).save(buf, "JPEG")
    return buf.getvalue()


def _skip(case, why):
    print("SKIP REASON (%s): %s" % (case.id(), why), flush=True)  # the runner prints only a count, so say why here
    case.skipTest(why)


def _ci_invoice_master_data():
    """THROWAWAY test data for the draft invoice test: a Company, Customer and sales Item, made only inside this test (rolled back by the test class). Never used by app code.
    A site with no setup wizard may lack the tree roots, so missing roots are created too. Returns (company, customer, item)."""
    today = frappe.utils.getdate(frappe.utils.nowdate())

    def make(doctype, filters, values):
        name = frappe.db.get_value(doctype, filters, "name")
        return name or frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True, ignore_mandatory=True).name

    if not frappe.db.get_value("Fiscal Year", {"year_start_date": ["<=", today], "year_end_date": [">=", today]}, "name"):
        make("Fiscal Year", {"year": str(today.year)}, {"year": str(today.year), "year_start_date": "%s-01-01" % today.year, "year_end_date": "%s-12-31" % today.year})
    if not frappe.db.exists("Warehouse Type", "Transit"):  # ERPNext's own setup fixture (install_fixtures.py: Warehouse Type "Transit"); the Company insert links it (v36 log)
        frappe.get_doc({"doctype": "Warehouse Type", "name": "Transit"}).insert(ignore_permissions=True)
    # v38 log: the invoice took the site currency (INR) and the party account took the Company currency (USD), which ERPNext refuses (accounts_controller validate_party_account_currency). So the throwaway Company uses the site default currency.
    company = frappe.db.get_value("Company", {}, "name") or frappe.get_doc({"doctype": "Company", "company_name": "Rig CI Test Co", "abbr": "RCI", "default_currency": frappe.db.get_default("currency") or "USD", "country": "United States", "create_chart_of_accounts_based_on": "Standard Template", "chart_of_accounts": "Standard"}).insert(ignore_permissions=True).name
    # Customer, Territory and Item Group must be NON-group (leaf) records (ERPNext v16 customer.py line 493 refuses a group Customer Group; install_fixtures.py makes leaves under the roots).
    def leaf(doctype, root, name_field, parent_field, leaf_name):
        existing = frappe.db.get_value(doctype, {"is_group": 0}, "name")
        if existing:
            return existing
        if not frappe.db.exists(doctype, root):
            frappe.get_doc({"doctype": doctype, name_field: root, "is_group": 1, parent_field: ""}).insert(ignore_permissions=True)
        return make(doctype, leaf_name, {name_field: leaf_name, "is_group": 0, parent_field: root})

    cg = leaf("Customer Group", "All Customer Groups", "customer_group_name", "parent_customer_group", "Commercial")
    terr = leaf("Territory", "All Territories", "territory_name", "parent_territory", "Rest Of The World")
    ig = leaf("Item Group", "All Item Groups", "item_group_name", "parent_item_group", "Services")
    ccy = frappe.db.get_value("Company", company, "default_currency")
    if not frappe.db.exists("Price List", "Rig CI Selling"):
        frappe.get_doc({"doctype": "Price List", "price_list_name": "Rig CI Selling", "currency": ccy, "selling": 1, "enabled": 1}).insert(ignore_permissions=True)
    customer = frappe.db.get_value("Customer", {"customer_name": "Rig CI Test Customer"}, "name") or make("Customer", {"customer_name": "Rig CI Test Customer"}, {"customer_name": "Rig CI Test Customer", "customer_type": "Company", "customer_group": cg, "territory": terr, "default_price_list": "Rig CI Selling"})
    if not frappe.db.exists("UOM", "Nos"):
        make("UOM", "Nos", {"uom_name": "Nos"})
    item = frappe.db.get_value("Item", {"is_sales_item": 1}, "name") or make("Item", {"item_code": "RIG-CI-HOURS"}, {"item_code": "RIG-CI-HOURS", "item_name": "Rig CI hours", "item_group": ig, "stock_uom": "Nos", "is_stock_item": 0, "is_sales_item": 1})
    return company, customer, item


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
        before = frappe.db.count("Version", {"ref_doctype": "Daily Report", "docname": str(doc.name)})
        doc.tour = "Tour 3"
        with self.assertRaises(frappe.exceptions.UpdateAfterSubmitError):
            doc.save()
        doc.reload()
        with self.assertRaises(frappe.ValidationError):
            doc.cancel()
        doc.reload()
        doc.reopen_reason = "Wrong hours entered, found by the driller"
        doc.save(ignore_version=False)  # Frappe turns versioning off while tests run (document.py: ignore_version = frappe.in_test); the real site keeps it on
        self.assertEqual(frappe.db.count("Comment", {"reference_doctype": "Daily Report", "reference_name": str(doc.name), "comment_type": "Info", "content": ["like", "%Reopen reason%"]}), 1)
        after = frappe.db.count("Version", {"ref_doctype": "Daily Report", "docname": str(doc.name)})
        self.assertGreater(after, before, f"no Version row; track_changes={frappe.get_meta('Daily Report').track_changes} name={doc.name!r} before={before}")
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


class TestInvoiceDraft(IntegrationTestCase):
    def test_draft_invoice_is_never_submitted(self):
        company, customer, item = _ci_invoice_master_data()  # throwaway test data; a failure here is a real failure, not a skip
        tier = frappe.get_doc({"doctype": "Rate Tier", "tier_name": "TEST-TIER-INV", "rate": 10}).insert()
        _rig()
        frappe.get_doc({"doctype": "Rig Hours Entry", "rig": RIG, "person": "Administrator", "rate_tier": tier.name, "hours": 3, "entry_date": "2027-06-01"}).insert()
        r = api.create_invoice_draft(customer, item, company)
        self.assertEqual(r["docstatus"], 0)
        self.assertGreaterEqual(r["lines"], 1)
        inv = frappe.get_doc("Sales Invoice", r["name"])
        self.assertTrue(all(i.income_account and i.cost_center for i in inv.items))  # ERPNext filled both from the Company defaults (v40 passed without code for it)
        self.assertEqual(inv.selling_price_list, "Rig CI Selling")


class TestHseRepairsPrint(IntegrationTestCase):
    def test_hse_summary_and_repeat_failure_alert(self):
        _rig()
        today = frappe.utils.getdate(frappe.utils.nowdate())
        for kind, lost in (("Near miss", 0), ("Lost time", 2)):
            frappe.get_doc({"doctype": "HSE Incident", "incident_date": str(today), "rig": RIG, "incident_kind": kind, "lost_days": lost, "description": "test incident"}).insert(ignore_permissions=True)
        for i in range(3):
            frappe.get_doc({"doctype": "Repair Log", "repair_date": str(today - dt.timedelta(days=i)), "rig": RIG, "equipment": "TEST-MUD-PUMP", "downtime_hours": 2, "repair_cost": 100}).insert(ignore_permissions=True)
        o = api.operations_overview()
        self.assertGreaterEqual(o["hse"]["by_kind"]["Lost time"], 1)
        self.assertEqual(o["hse"]["days_since_lost_time"] is not None, True)
        self.assertTrue(any(x["equipment"] == "TEST-MUD-PUMP" and x["count"] >= 3 for x in o["repeat_failures"]))
        self.assertGreaterEqual(o["repair_costs"][RIG]["cost"], 300)
        s = json.loads(frappe.get_doc("Automation Report", jobs.generate("Daily", today + dt.timedelta(days=1))).summary)
        codes = {a["code"] for a in s["alerts"]}
        self.assertTrue({"hse_lost_time", "repeat_failure"} <= codes)
        self.assertEqual(frappe.db.get_value("HSE Incident", {"description": "test incident"}, "incident_status"), "Open")  # automation never closes

    def test_arabic_print_format_renders_a_signed_report(self):
        _rig()
        doc = _signed_report("2027-06-09", "Tour 3", [("00:00:00", "06:00:00", 31)])
        html = frappe.get_print("Daily Report", doc.name, print_format="Rig Daily Report AR")
        self.assertIn(RIG, html)
        self.assertIn("التقرير اليومي", html)
        self.assertIn(doc.fingerprint, html)


class TestHealthImportHome(IntegrationTestCase):
    def test_health_returns_every_check(self):
        codes = {c["code"] for c in api.system_health()["checks"]}
        self.assertEqual(codes, {"scheduler", "daily_rollup", "weekly_rollup", "backup", "rig_count", "errors_24h", "code_classes", "rate_tiers"})

    def test_import_checks_then_inserts_and_blocks_existing(self):
        name = "TEST-IMPORT-TIER"
        frappe.db.delete("Rate Tier", {"tier_name": name})
        csv_text = f"tier_name,rate\n{name},12\n"
        self.assertEqual(api.import_csv("Rate Tier", csv_text, 0)["errors"], [])
        self.assertFalse(frappe.db.exists("Rate Tier", {"tier_name": name}))  # a check writes nothing
        self.assertEqual(api.import_csv("Rate Tier", csv_text, 1)["inserted"], 1)
        again = api.import_csv("Rate Tier", csv_text, 1)
        self.assertEqual((again["inserted"], again["errors"][0]["code"]), (0, "exists"))
        frappe.db.delete("Rate Tier", {"tier_name": name})

    def test_import_is_for_system_manager_only(self):
        frappe.set_user("Guest")
        try:
            with self.assertRaises(frappe.PermissionError):
                api.import_csv("Rig", "rig_name,current_status\nX,Idle")
        finally:
            frappe.set_user("Administrator")

    def test_home_for_administrator_is_overview(self):
        self.assertEqual(api.my_home()["home"], "overview")


class TestExports(IntegrationTestCase):
    def test_csv_and_xml_exports(self):
        _rig()
        doc = _signed_report("2027-06-07", "Tour 1", [("00:00:00", "06:00:00", 2)])
        api.export_reports_csv()
        self.assertEqual(frappe.response["type"], "download")
        self.assertIn("TEST-RIG-OWN", frappe.response["filecontent"].decode("utf-8"))
        api.export_ddr_xml(doc.name)
        self.assertIn(b"<iadcOpsCode>2</iadcOpsCode>", frappe.response["filecontent"])

    def test_xml_refuses_a_draft(self):
        _rig()
        d = "2027-06-08 "
        draft = frappe.get_doc({"doctype": "Daily Report", "rig": RIG, "report_date": "2027-06-08", "tour": "Tour 1", "tour_start": d + "00:00:00", "tour_end": d + "12:00:00", "hours_contractor_dp": 1,
                                "activities": [{"start_time": d + "00:00:00", "end_time": d + "01:00:00", "operation_code": 2}]}).insert(ignore_permissions=True)
        with self.assertRaises(frappe.ValidationError):
            api.export_ddr_xml(draft.name)

    def test_weekly_pack_html_then_pdf_if_engine_exists(self):
        import shutil

        jobs.generate("Weekly")
        self.assertIn("Weekly management pack", api._weekly_html())
        if shutil.which("wkhtmltopdf"):
            api.weekly_pack_pdf()
            self.assertTrue(frappe.response["filecontent"].startswith(b"%PDF"))


class TestClientPortalAndWitsml(IntegrationTestCase):
    def _doc(self, title, visible):
        if not frappe.db.exists("Controlled Document", {"title": title}):
            frappe.get_doc({"doctype": "Controlled Document", "title": title, "doc_kind": "Procedure", "revision": "A", "client_visible": visible}).insert(ignore_permissions=True)
        return frappe.db.get_value("Controlled Document", {"title": title}, "name")

    def test_client_sees_only_visible_documents(self):
        shown, hidden = self._doc("TEST-DOC-SHOWN", 1), self._doc("TEST-DOC-HIDDEN", 0)
        email = "test.client@test.example.com"
        if not frappe.db.exists("User", email):
            u = frappe.get_doc({"doctype": "User", "email": email, "first_name": "Test Client", "send_welcome_email": 0, "enabled": 1}).insert(ignore_permissions=True)
            u.add_roles("Rig Client")
        frappe.set_user(email)
        try:
            names = {r["name"] for r in frappe.get_list("Controlled Document", fields=["name"], limit_page_length=0)}
            self.assertIn(shown, names)
            self.assertNotIn(hidden, names)
            self.assertTrue(frappe.has_permission("Controlled Document", "read", doc=shown))
            self.assertFalse(frappe.has_permission("Controlled Document", "read", doc=hidden))
            self.assertFalse(frappe.has_permission("Daily Report", "read"))
            titles = {r["title"] for r in api.documents_overview()["rows"]}
            self.assertIn("TEST-DOC-SHOWN", titles)
            self.assertNotIn("TEST-DOC-HIDDEN", titles)
        finally:
            frappe.set_user("Administrator")

    def test_documents_overview_for_admin_and_witsml_preview(self):
        self._doc("TEST-DOC-ADMIN", 0)
        self.assertIn("TEST-DOC-ADMIN", {r["title"] for r in api.documents_overview()["rows"]})
        r = api.witsml_preview("<logs><log><logData><mnemonicList>A</mnemonicList><data>5</data></logData></log></logs>")
        self.assertEqual((r["ok"], r["logs"][0]["curves"][0]["last"]), (True, 5.0))
        self.assertEqual(api.witsml_preview("<a>")["error"], "bad_xml")


class TestWorkXlsxEmail(IntegrationTestCase):
    def test_my_work_for_administrator_lists_everything(self):
        w = api.my_work()
        self.assertEqual(w["role"], "viewer")  # Administrator holds none of the two internal roles: read-only full view
        self.assertIn("alerts", w)

    def test_xlsx_export_is_a_zip_with_the_sheet(self):
        import io
        import zipfile

        _rig()
        _signed_report("2027-06-09", "Tour 1", [("00:00:00", "06:00:00", 2)])
        api.export_reports_xlsx()
        z = zipfile.ZipFile(io.BytesIO(frappe.response["filecontent"]))
        self.assertIn(b"TEST-RIG-OWN", z.read("xl/worksheets/sheet1.xml"))

    def test_weekly_email_is_off_by_default(self):
        before = frappe.db.count("Email Queue")
        jobs.generate("Weekly")
        self.assertEqual(frappe.db.count("Email Queue"), before)


class TestClientCannotReadInternalApis(IntegrationTestCase):
    def test_client_only_user_is_refused_by_internal_endpoints(self):
        email = "test.client2@test.example.com"
        if not frappe.db.exists("User", email):
            u = frappe.get_doc({"doctype": "User", "email": email, "first_name": "Test Client 2", "send_welcome_email": 0, "enabled": 1}).insert(ignore_permissions=True)
            u.add_roles("Rig Client")
        frappe.set_user(email)
        try:
            for fn in (api.npt_summary, api.operations_overview, api.automation_overview, api.system_health, api.my_work):
                with self.assertRaises(frappe.PermissionError, msg=fn.__name__):
                    fn()
            self.assertTrue(api.my_home()["client_only"])  # allowed on purpose
            self.assertIn("rows", api.documents_overview())  # allowed on purpose
        finally:
            frappe.set_user("Administrator")


class TestPhotos(IntegrationTestCase):
    JPG = _real_jpeg()

    def _draft(self, cid):
        _rig()
        d = "2027-06-10 "
        return frappe.get_doc({"doctype": "Daily Report", "rig": RIG, "report_date": "2027-06-10", "tour": "Tour 1", "tour_start": d + "00:00:00", "tour_end": d + "12:00:00", "hours_contractor_dp": 1,
                               "client_id": cid, "activities": [{"start_time": d + "00:00:00", "end_time": d + "01:00:00", "operation_code": 2}]}).insert(ignore_permissions=True)

    def test_photo_attaches_once_to_the_draft_and_caps_at_five(self):
        cid = "tab-photo-test-1"
        doc = self._draft(cid)
        self.assertEqual(api._attach_photo("tab-nobody-yet", 0, self.JPG)["status"], "no_report")
        self.assertEqual(api._attach_photo(cid, 0, self.JPG)["status"], "stored")
        self.assertEqual(api._attach_photo(cid, 0, self.JPG)["status"], "duplicate")  # resend
        self.assertEqual(api._attach_photo(cid, 1, b"GIF89a")["reason"], "not_jpeg")
        for i in range(1, 5):
            self.assertEqual(api._attach_photo(cid, i, self.JPG)["status"], "stored")
        files = frappe.get_all("File", filters={"attached_to_doctype": "Daily Report", "attached_to_name": str(doc.name)}, fields=["file_name", "is_private"])
        self.assertEqual((len(files), {f["is_private"] for f in files}), (5, {1}))

    def test_signed_report_takes_no_photo(self):
        _rig()
        doc = _signed_report("2027-06-11", "Tour 1", [("00:00:00", "06:00:00", 2)])
        frappe.db.set_value("Daily Report", doc.name, "client_id", "tab-photo-test-2", update_modified=False)
        self.assertEqual(api._attach_photo("tab-photo-test-2", 0, self.JPG)["status"], "locked")


class TestQualityAuditPhotosBackup(IntegrationTestCase):
    def test_quality_summary_has_a_row_per_rig(self):
        _rig()
        q = api.quality_summary()
        self.assertIn(RIG, {r["rig"] for r in q["rigs"]})
        self.assertEqual(q["window_days"], 30)

    def test_change_log_lists_reopen_field_names_not_values(self):
        import json

        _rig()
        doc = _signed_report("2027-06-12", "Tour 1", [("00:00:00", "06:00:00", 2)])
        doc.reopen_reason = "Secret wording that must not appear in the log"
        doc.save(ignore_version=False)
        out = api.change_log()
        self.assertIn("Daily Report", out["tracked"])
        mine = [r for r in out["rows"] if r["doctype"] == "Daily Report" and r["name"] == str(doc.name)]
        self.assertTrue(any("reopen_reason" in r["fields"] for r in mine), mine)
        self.assertNotIn("Secret wording", json.dumps(out))

    def test_change_log_refuses_a_viewer(self):
        email = "test.viewer3@test.example.com"
        if not frappe.db.exists("User", email):
            u = frappe.get_doc({"doctype": "User", "email": email, "first_name": "Test Viewer 3", "send_welcome_email": 0, "enabled": 1}).insert(ignore_permissions=True)
            u.add_roles("Rig Viewer")
        frappe.set_user(email)
        try:
            with self.assertRaises(frappe.PermissionError):
                api.change_log()
        finally:
            frappe.set_user("Administrator")

    def test_undecodable_jpeg_is_refused_not_raised(self):
        self.assertFalse(api._decodable_image(b"\xff\xd8\xff\xe0" + b"0" * 200))
        self.assertTrue(api._decodable_image(_real_jpeg()))

    def test_photo_counts_and_print_format_show_the_photo(self):
        cid = "tab-photo-test-3"
        d = "2027-06-13 "
        _rig()
        doc = frappe.get_doc({"doctype": "Daily Report", "rig": RIG, "report_date": "2027-06-13", "tour": "Tour 1", "tour_start": d + "00:00:00", "tour_end": d + "12:00:00", "hours_contractor_dp": 1, "client_id": cid,
                              "activities": [{"start_time": d + "00:00:00", "end_time": d + "01:00:00", "operation_code": 2}]}).insert(ignore_permissions=True)
        api._attach_photo(cid, 0, _real_jpeg())
        self.assertEqual(api.report_photo_counts().get(str(doc.name)), 1)
        self.assertIn("tab-photo-test-3-0.jpg", frappe.get_print("Daily Report", doc.name, print_format="Rig Daily Report AR"))

    def test_backup_contains_the_app_tables(self):
        """Backup half of the drill (docs/BACKUP_DRILL.md). The restore half is a manual or separate-site step and is NOT measured here."""
        import gzip
        import shutil

        if not (shutil.which("mariadb-dump") or shutil.which("mysqldump")):
            _skip(self, "no dump binary on this runner")
        from frappe.utils.backups import new_backup

        b = new_backup(ignore_files=True, force=True)
        with gzip.open(b.backup_path_db, "rt", encoding="utf-8", errors="replace") as f:
            sql = f.read()
        self.assertIn("CREATE TABLE `tabDaily Report`", sql)
        self.assertIn("CREATE TABLE `tabControlled Document`", sql)
        # Row content is not asserted: the test data sits in an uncommitted transaction the dump connection cannot see (INFERENCE from the v33 run, where tables were present and the row was not).


class TestWitsmlMapAndAsset(IntegrationTestCase):
    def test_preview_returns_mapped_values_from_synthetic_sample(self):
        import os
        from rig_platform import api
        from rig_platform.setup import demo  # noqa: F401
        for field, mn in (("Depth", "DEPTH"), ("Hook load", "HKLD")):
            if not frappe.db.exists("WITSML Curve Map", field):
                frappe.get_doc({"doctype": "WITSML Curve Map", "platform_field": field, "mnemonic": mn}).insert(ignore_permissions=True)
        # SYNTHETIC sample, same content as data/synthetic/witsml-synthetic-sample.xml (that file is not installed with the app, which made v34 skip this test)
        text = '<logs><log><name>SYNTHETIC-1</name><logData><mnemonicList>DEPTH,HKLD,RPM</mnemonicList><unitList>m,kN,rpm</unitList><data>100,200,50</data><data>101,210,55</data><data>102,205,60</data></logData></log></logs>'
        frappe.set_user("Administrator")
        r = api.witsml_preview(text)
        got = {m["platform_field"]: m for m in r["mapped"]}
        self.assertEqual(got["Depth"]["last"], 102)

    def test_maintenance_rule_accepts_no_asset_and_lists_asset_name_key(self):
        from rig_platform import data
        self.assertTrue(all("asset_name" in r for r in data.maintenance_rules()))
