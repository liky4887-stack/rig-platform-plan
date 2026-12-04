"""CI-only demo data for the screenshots. Refuses to run unless the site has allow_tests set (the CI install sets it).
Every record here is fake: rigs named DEMO-1..12, a throwaway viewer user. Never run on a real site."""
import frappe

VIEWER = "ci.viewer@test.example.com"
COMPANY_MAN = "ci.companyman@test.example.com"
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
            frappe.get_doc({"doctype": "Rig", "rig_name": name, "current_status": st, "is_pilot_rig": 1 if i == 1 else 0}).insert(ignore_permissions=True)
    if not frappe.db.exists("User", VIEWER):
        u = frappe.get_doc({"doctype": "User", "email": VIEWER, "first_name": "CI Viewer", "send_welcome_email": 0, "enabled": 1, "new_password": PASSWORD, "language": "ar"})
        u.insert(ignore_permissions=True)
        u.add_roles("Rig Viewer")
    if not frappe.db.exists("User", COMPANY_MAN):
        c = frappe.get_doc({"doctype": "User", "email": COMPANY_MAN, "first_name": "CI Company Man", "send_welcome_email": 0, "enabled": 1, "new_password": PASSWORD, "language": "ar"})
        c.insert(ignore_permissions=True)
        c.add_roles("Rig Company Man")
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
    frappe.db.commit()
