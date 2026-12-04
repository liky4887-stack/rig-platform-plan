import frappe
from frappe.model.document import Document

from rig_platform.logic.messages import translate


def _msg(text):
    return translate(text, getattr(frappe.local, "lang", "ar") or "ar")


class MaintenanceRule(Document):
    """Owner-added scope (research list). Data entered by people; automation only reads it."""
