"""Rig. Source: review L42 (three statuses), L60 (fleet view of all 12 rigs)."""
from frappe.model.document import Document

from rig_platform.logic import status as logic


class Rig(Document):
    def validate(self):
        logic.validate_status(self.current_status)
