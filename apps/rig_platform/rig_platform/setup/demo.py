"""CI-only demo data for the screenshots. Refuses to run unless the site has allow_tests set (the CI install sets it).
Every record here is fake: rigs named DEMO-1..12, a throwaway viewer user. Never run on a real site."""
import frappe

VIEWER = "ci.viewer@test.example.com"
COMPANY_MAN = "ci.companyman@test.example.com"
ADMIN = "ci.admin@test.example.com"
CLIENT = "ci.client@test.example.com"
PASSWORD = "ci-throwaway-1"  # exists only on the ephemeral CI site


def seed_ci_demo():
    if not frappe.conf.get("allow_tests"):
        frappe.throw("seed_ci_demo only runs on a test site (allow_tests)")
    from rig_platform.setup.install import ensure_roles

    ensure_roles()
    statuses = ["Operating"] * 7 + ["Being prepared"] * 2 + ["Idle"] * 3
    for i, st in enumerate(statuses, 1):
        name = f"DEMO-{i}"
        if not frappe.db.exists("Rig", name):
            frappe.get_doc({"doctype": "Rig", "rig_name": name, "current_status": st, "rig_type": "Jack-up" if i == 3 else "Land", "location": f"Demo field {i}", "is_pilot_rig": 1 if i == 1 else 0}).insert(ignore_permissions=True)
    if not frappe.db.exists("User", VIEWER):
        u = frappe.get_doc({"doctype": "User", "email": VIEWER, "first_name": "CI Viewer", "send_welcome_email": 0, "enabled": 1, "new_password": PASSWORD, "language": "ar"})
        u.insert(ignore_permissions=True)
        u.add_roles("Rig Viewer")
    if not frappe.db.exists("User", COMPANY_MAN):
        c = frappe.get_doc({"doctype": "User", "email": COMPANY_MAN, "first_name": "CI Company Man", "send_welcome_email": 0, "enabled": 1, "new_password": PASSWORD, "language": "ar"})
        c.insert(ignore_permissions=True)
        c.add_roles("Rig Company Man")
    if not frappe.db.exists("User", ADMIN):
        a = frappe.get_doc({"doctype": "User", "email": ADMIN, "first_name": "CI Admin", "send_welcome_email": 0, "enabled": 1, "new_password": PASSWORD, "language": "ar"})
        a.insert(ignore_permissions=True)
        a.add_roles("System Manager")
    if not frappe.db.exists("User", CLIENT):
        c2 = frappe.get_doc({"doctype": "User", "email": CLIENT, "first_name": "CI Client", "send_welcome_email": 0, "enabled": 1, "new_password": PASSWORD, "language": "ar"})
        c2.insert(ignore_permissions=True)
        c2.add_roles("Rig Client")
    for title, kind, rev, until, vis in (("DEMO procedure: well control", "Procedure", "B", None, 1), ("DEMO certificate: top drive", "Equipment certificate", "1", "2027-07-01", 1), ("DEMO internal inspection note", "Inspection report", "A", "2027-04-01", 0)):
        if not frappe.db.exists("Controlled Document", {"title": title}):
            frappe.get_doc({"doctype": "Controlled Document", "title": title, "doc_kind": kind, "revision": rev, "valid_until": until, "client_visible": vis, "rig": "DEMO-1"}).insert(ignore_permissions=True)
    if not frappe.db.exists("Daily Report", {"rig": "DEMO-1"}):
        doc = frappe.get_doc({
            "doctype": "Daily Report", "rig": "DEMO-1", "report_date": "2027-05-01", "tour": "Tour 1",
            "tour_start": "2027-05-01 00:00:00", "tour_end": "2027-05-01 12:00:00", "hours_contractor_dp": 6, "hours_standby": 2,
            "signed_by": "Administrator", "app_build": "ci",
            "activities": [{"start_time": "2027-05-01 00:00:00", "end_time": "2027-05-01 06:00:00", "operation_code": 2}],
            "crew": [{"crew_position": "Driller", "crew_name": "Demo Person", "hours": 12}],
        }).insert(ignore_permissions=True)
        doc.submit()
    # billing demo: one tier with a rate, one without (shows "not computed"). Fake numbers, CI site only.
    for tn, rate in (("DEMO-TIER-A", 100), ("DEMO-TIER-B", 0)):
        if not frappe.db.exists("Rate Tier", tn):
            frappe.get_doc({"doctype": "Rate Tier", "tier_name": tn, "rate": rate}).insert(ignore_permissions=True)
    if not frappe.db.exists("Rig Hours Entry", {"rig": "DEMO-1"}):
        for rig, tier, hrs in (("DEMO-1", "DEMO-TIER-A", 12), ("DEMO-1", "DEMO-TIER-A", 12), ("DEMO-2", "DEMO-TIER-B", 8)):
            frappe.get_doc({"doctype": "Rig Hours Entry", "rig": rig, "person": "Administrator", "rate_tier": tier, "hours": hrs, "entry_date": "2027-05-01"}).insert(ignore_permissions=True)
    if not frappe.db.exists("Copilot Proposal", {"proposal_text": "Demo proposal"}):
        frappe.get_doc({"doctype": "Copilot Proposal", "proposal_text": "Demo proposal"}).insert(ignore_permissions=True)
    # owner-added modules demo (fake data). Class mapping and codes are made up for the demo, not IADC meanings.
    for code, cls in ((2, "Productive"), (3, "Standby"), (4, "Down")):
        if not frappe.db.exists("Code Class", {"code": code}):
            frappe.get_doc({"doctype": "Code Class", "code": code, "activity_class": cls}).insert(ignore_permissions=True)
    if not frappe.db.exists("Daily Report", {"rig": "DEMO-2"}):
        d = "2027-05-01 "
        r2 = frappe.get_doc({"doctype": "Daily Report", "rig": "DEMO-2", "report_date": "2027-05-01", "tour": "Tour 1", "tour_start": d + "00:00:00", "tour_end": d + "12:00:00", "hours_contractor_dp": 8, "signed_by": "Administrator", "app_build": "ci",
                             "activities": [{"start_time": d + "00:00:00", "end_time": d + "08:00:00", "operation_code": 2}, {"start_time": d + "08:00:00", "end_time": d + "10:00:00", "operation_code": 3}, {"start_time": d + "10:00:00", "end_time": d + "12:00:00", "operation_code": 4}]}).insert(ignore_permissions=True)
        r2.submit()
    import datetime as _dt

    td = frappe.utils.getdate(frappe.utils.nowdate())
    if not frappe.db.exists("Spare Part", "DEMO-FILTER"):
        frappe.get_doc({"doctype": "Spare Part", "part_code": "DEMO-FILTER", "part_name": "Demo filter", "rig": "DEMO-1", "on_hand": 1, "reorder_level": 3, "unit_cost": 40}).insert(ignore_permissions=True)
        frappe.get_doc({"doctype": "Spare Part", "part_code": "DEMO-SEAL", "part_name": "Demo seal", "rig": "DEMO-2", "on_hand": 12, "reorder_level": 4}).insert(ignore_permissions=True)
    for field, mn in (("Depth", "DEPTH"), ("Hook load", "HKLD")):  # DEMO mapping for the synthetic sample only, not a real source's names
        if not frappe.db.exists("WITSML Curve Map", field):
            frappe.get_doc({"doctype": "WITSML Curve Map", "platform_field": field, "mnemonic": mn}).insert(ignore_permissions=True)
    # rigs tree demo (owner's sketch 2026-12-03): crew split on board / off rig and one repair in the MR history. Fake people, CI only.
    for person, pos, rig, st2 in (("DEMO Person One", "Driller", "DEMO-1", "On board"), ("DEMO Person Two", "Roustabout", "DEMO-1", "On board"), ("DEMO Person Three", "Mechanic", "DEMO-1", "Off rig")):
        if not frappe.db.exists("Crew Member", {"person_name": person}):
            frappe.get_doc({"doctype": "Crew Member", "person_name": person, "position": pos, "rig": rig, "status": st2}).insert(ignore_permissions=True)
    if not frappe.db.exists("Repair Log", {"rig": "DEMO-1"}):
        frappe.get_doc({"doctype": "Repair Log", "rig": "DEMO-1", "equipment": "DEMO-PUMP", "repair_date": "2027-04-15", "downtime_hours": 4, "repair_cost": 1200, "part_code": "DEMO-FILTER"}).insert(ignore_permissions=True)
    if not frappe.db.exists("Maintenance Rule", {"equipment": "DEMO-PUMP"}):
        frappe.get_doc({"doctype": "Maintenance Rule", "rig": "DEMO-1", "equipment": "DEMO-PUMP", "interval_hours": 8, "last_service_date": "2027-04-01"}).insert(ignore_permissions=True)
        frappe.get_doc({"doctype": "Maintenance Rule", "rig": "DEMO-2", "equipment": "DEMO-TOPDRIVE", "interval_hours": 500, "last_service_date": "2027-04-01"}).insert(ignore_permissions=True)
    if not frappe.db.exists("Crew Certificate", {"person_name": "Demo Person A"}):
        for who, kind, days in (("Demo Person A", "Well control", -10), ("Demo Person B", "RigPass", 12), ("Demo Person C", "Medical", 200)):
            frappe.get_doc({"doctype": "Crew Certificate", "person_name": who, "certificate_kind": kind, "expiry_date": str(td + _dt.timedelta(days=days))}).insert(ignore_permissions=True)
    if not frappe.db.exists("HSE Incident", {"description": "Demo near miss"}):
        frappe.get_doc({"doctype": "HSE Incident", "incident_date": str(td - _dt.timedelta(days=2)), "rig": "DEMO-1", "incident_kind": "Near miss", "description": "Demo near miss"}).insert(ignore_permissions=True)
        frappe.get_doc({"doctype": "HSE Incident", "incident_date": str(td - _dt.timedelta(days=20)), "rig": "DEMO-2", "incident_kind": "Lost time", "lost_days": 2, "description": "Demo lost time", "incident_status": "Closed"}).insert(ignore_permissions=True)
    if not frappe.db.exists("Repair Log", {"equipment": "DEMO-PUMP"}):
        for i, cost in enumerate((120, 0, 90)):
            frappe.get_doc({"doctype": "Repair Log", "repair_date": str(td - _dt.timedelta(days=5 * i + 1)), "rig": "DEMO-1", "equipment": "DEMO-PUMP", "downtime_hours": 3, "repair_cost": cost}).insert(ignore_permissions=True)
    # automation demo: fixed dates so the numbers are the same on every run. The data is fake.
    import datetime as dt

    from rig_platform import jobs

    jobs.generate("Daily", dt.date(2027, 5, 2))
    jobs.generate("Weekly", dt.date(2027, 5, 3))
    frappe.db.commit()
