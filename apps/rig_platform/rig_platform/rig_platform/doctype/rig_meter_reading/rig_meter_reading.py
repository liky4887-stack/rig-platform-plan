import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, nowdate

from rig_platform.logic.meter import counter


class RigMeterReading(Document):
    def autoname(self):
        self.name = f"{self.maintenance_rule}-{getdate(self.reading_date).isoformat()}"

    def validate(self):
        if not self.is_new():
            frappe.throw(_("An equipment meter reading cannot be edited."))
        rule = frappe.get_doc("Maintenance Rule", self.maintenance_rule)
        rule.check_permission("read")
        row = frappe.db.get_value(
            "Maintenance Rule", rule.name, ["rig", "asset", "last_service_date", "use_equipment_meter"], as_dict=True, for_update=True
        )
        if not row or not row.use_equipment_meter or not row.asset or not row.last_service_date:
            frappe.throw(_("Enable equipment hour meter on a maintenance rule linked to a submitted asset."))
        asset = frappe.db.get_value("Asset", row.asset, ["docstatus", "company"], as_dict=True)
        if not asset or asset.docstatus != 1:
            frappe.throw(_("Enable equipment hour meter on a maintenance rule linked to a submitted asset."))
        if not asset.company or asset.company != frappe.db.get_value("Rig", row.rig, "maintenance_company"):
            frappe.throw(_("Select an asset that belongs to the rig's maintenance company."))
        day = getdate(self.reading_date)
        if day < getdate(row.last_service_date) or day > getdate(nowdate()):
            frappe.throw(_("The reading date must be between the last service date and today."))
        if day > getdate(row.last_service_date) and not frappe.db.get_value(
            "Rig Meter Reading", {"maintenance_rule": rule.name, "reading_date": row.last_service_date}, "name", for_update=True
        ):
            frappe.throw(_("Record the meter reading on the last service date before adding later readings."))
        try:
            value = counter(self.meter_hours)
        except ValueError:
            frappe.throw(_("Enter cumulative hours as a non-negative number with up to two decimal places."))
        self.evidence_note = (self.evidence_note or "").strip()
        if not self.evidence_note:
            frappe.throw(_("Enter the source or service reference."))
        latest = frappe.db.get_value(
            "Rig Meter Reading", {"maintenance_rule": rule.name}, ["reading_date", "meter_hours"],
            order_by="reading_date desc", as_dict=True, for_update=True,
        )
        if latest and (day <= getdate(latest.reading_date) or value < counter(latest.meter_hours)):
            frappe.throw(_("Enter a later reading date and a counter value that does not go backwards."))
        self.rig, self.asset = row.rig, row.asset

    def on_trash(self):
        frappe.throw(_("An equipment meter reading cannot be deleted."))
