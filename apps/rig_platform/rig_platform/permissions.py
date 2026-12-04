"""Row rules for the Rig Client role (hooks: permission_query_conditions and has_permission). Logic lives in logic/permissions.py."""
import frappe

from rig_platform.logic import permissions as P


def documents_conditions(user=None):
    if P.is_client_only(frappe.get_roles(user or frappe.session.user)):
        return "`tabControlled Document`.`client_visible` = 1"
    return ""


def documents_has_permission(doc, ptype=None, user=None, **kwargs):
    if P.is_client_only(frappe.get_roles(user or frappe.session.user)) and not P.client_may_read_document({"client_visible": doc.get("client_visible")}):
        return False
    return True  # Frappe treats a falsy result (including None) as a denial, so allow must be explicit
