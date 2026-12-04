import frappe
from frappe.model.document import Document

from rig_platform.logic.messages import translate


def _msg(text):
    return translate(text, getattr(frappe.local, "lang", "ar") or "ar")


class CodeClass(Document):
    """Owner-added scope (research list). Data entered by people; automation only reads it."""
    def validate(self):
        if frappe.db.exists("Code Class", {"code": self.code, "name": ["!=", self.name or ""]}):
            frappe.throw(_msg("This operation code already has a class"))

