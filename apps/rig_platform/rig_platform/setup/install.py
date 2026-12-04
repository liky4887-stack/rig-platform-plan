"""Creates the three roles on install (matrix: logic/permissions.py)."""
import frappe

from rig_platform.logic.permissions import ROLES


def ensure_roles():
    for role in ROLES:
        if not frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)


def after_install():
    ensure_roles()
