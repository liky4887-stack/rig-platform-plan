"""Hours by person and by rate tier (review L125)."""
from frappe.model.document import Document


class RigHoursEntry(Document):
    def validate(self):
        if (self.hours or 0) < 0:
            import frappe

            frappe.throw(_msg("Hours cannot be negative"))


def _msg(text):
    import frappe

    from rig_platform.logic.messages import translate

    return translate(text, getattr(frappe.local, "lang", "ar") or "ar")
