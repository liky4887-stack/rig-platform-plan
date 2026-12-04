"""Hours by person and by rate tier (review L125)."""
from frappe.model.document import Document


class RigHoursEntry(Document):
    def validate(self):
        if (self.hours or 0) < 0:
            import frappe

            frappe.throw("Hours cannot be negative")
