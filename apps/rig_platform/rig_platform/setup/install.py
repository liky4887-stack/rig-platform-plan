"""Creates the three roles on install (matrix: logic/permissions.py)."""
import frappe

from rig_platform.logic.permissions import CLIENT, ROLES


def ensure_roles():
    for role in ROLES:
        if not frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)


    if not frappe.db.exists("Role", CLIENT):  # portal role: no desk access (owner-added, research item 15)
        frappe.get_doc({"doctype": "Role", "role_name": CLIENT, "desk_access": 0}).insert(ignore_permissions=True)


def after_install():
    ensure_roles()
    from rig_platform.setup.iadc import import_main_codes

    import_main_codes()
    from rig_platform.setup.print_format import ensure_print_formats

    ensure_print_formats()
