"""Rig Status Change: one row per change, so hours by status can be summed (review L125)."""
from frappe.model.document import Document

from rig_platform.logic import status as logic


class RigStatusChange(Document):
    def validate(self):
        logic.validate_status(self.status)

    def on_update(self):
        # keep the Rig's current status in step with its latest change
        import frappe

        latest = frappe.get_all("Rig Status Change", filters={"rig": self.rig}, fields=["status", "changed_at"], order_by="changed_at desc", limit=1)
        if latest:
            frappe.db.set_value("Rig", self.rig, "current_status", latest[0]["status"])
