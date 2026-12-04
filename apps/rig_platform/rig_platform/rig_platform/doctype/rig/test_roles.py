"""Per-role tests on a real site. Roles are INFERENCE (see logic/permissions.py). UNVERIFIED until the Actions run page shows them."""
import frappe
from frappe.tests import IntegrationTestCase

from rig_platform.logic import permissions as P
from rig_platform.setup.install import ensure_roles

RIGHTS = {"read": "read", "write": "write", "create": "create", "submit": "submit", "delete": "delete"}


def make_user(role: str) -> str:
    """Idempotent: the test runner can reach this twice, and a snapshot read may not see a row committed on another connection."""
    email = f"{role.lower().replace(' ', '.')}@test.example.com"
    frappe.db.savepoint("make_user")
    try:
        u = frappe.get_doc({"doctype": "User", "email": email, "first_name": role, "send_welcome_email": 0, "enabled": 1})
        u.add_roles(role)
        u.insert(ignore_permissions=True)
    except frappe.DuplicateEntryError:
        frappe.db.rollback(save_point="make_user")
    u = frappe.get_doc("User", email)
    if role not in [r.role for r in u.roles]:
        u.add_roles(role)
    return email


class TestRoles(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ensure_roles()
        cls.users = {role: make_user(role) for role in P.ROLES}

    def test_roles_exist(self):
        for role in P.ROLES:
            self.assertTrue(frappe.db.exists("Role", role))

    def test_matrix_holds_on_the_site(self):
        for doctype, by_role in P.MATRIX.items():
            for role in P.ROLES:
                for right in ("read", "write", "create", "submit", "delete"):
                    if right == "submit" and doctype != "Daily Report":
                        continue
                    got = bool(frappe.has_permission(doctype, right, user=self.users[role]))
                    self.assertEqual(got, P.allowed(doctype, role, right), f"{role} {right} {doctype}")

    def test_viewer_cannot_create_a_daily_report(self):
        self.assertFalse(frappe.has_permission("Daily Report", "create", user=self.users[P.VIEWER]))

    def test_approver_cannot_submit_daily_report(self):
        self.assertFalse(frappe.has_permission("Daily Report", "submit", user=self.users[P.APPROVER]))

    def test_company_man_can_submit_daily_report_but_not_delete(self):
        u = self.users[P.COMPANY_MAN]
        self.assertTrue(frappe.has_permission("Daily Report", "submit", user=u))
        self.assertFalse(frappe.has_permission("Daily Report", "delete", user=u))

    def test_approver_can_approve_someone_elses_proposal(self):
        frappe.set_user(self.users[P.COMPANY_MAN])
        try:
            p = frappe.get_doc({"doctype": "Copilot Proposal", "proposal_text": "role test"}).insert()
            self.assertEqual(p.requester, self.users[P.COMPANY_MAN])
        finally:
            frappe.set_user("Administrator")
        frappe.set_user(self.users[P.APPROVER])
        try:
            p = frappe.get_doc("Copilot Proposal", p.name)
            p.status = "Approved"
            p.save()
            self.assertEqual(p.approver, self.users[P.APPROVER])
        finally:
            frappe.set_user("Administrator")

    def test_requester_cannot_approve_own_proposal_even_as_approver(self):
        email = make_user(P.APPROVER)
        frappe.set_user(email)
        try:
            p = frappe.get_doc({"doctype": "Copilot Proposal", "proposal_text": "own"}).insert()
            p.status = "Approved"
            with self.assertRaises(frappe.PermissionError):
                p.save()
        finally:
            frappe.set_user("Administrator")
