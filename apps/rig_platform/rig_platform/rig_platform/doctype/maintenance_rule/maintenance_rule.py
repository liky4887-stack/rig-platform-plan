import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, nowdate


class MaintenanceRule(Document):
    def validate(self):
        if self.use_equipment_meter and (
            not self.asset or frappe.db.get_value("Asset", self.asset, "docstatus") != 1 or not self.interval_hours or self.interval_hours <= 0
        ):
            frappe.throw(_("Equipment hour meter tracking requires a submitted asset and a positive interval."))
        before = self.get_doc_before_save()
        if self.use_equipment_meter or (before and before.use_equipment_meter):
            if before:
                frappe.db.get_value("Maintenance Rule", self.name, "name", for_update=True)
                if frappe.db.get_value("Rig Meter Reading", {"maintenance_rule": self.name}, "name", for_update=True):
                    if any(before.get(k) != self.get(k) for k in ("rig", "asset", "use_equipment_meter")):
                        frappe.throw(_("This meter already has readings. Keep its rig, asset and measurement method unchanged."))
        if self.use_equipment_meter:
            company = frappe.db.get_value("Rig", self.rig, "maintenance_company")
            if not company or frappe.db.get_value("Asset", self.asset, "company") != company:
                frappe.throw(_("Select an asset that belongs to the rig's maintenance company."))
        if self.use_equipment_meter and getdate(self.last_service_date) > getdate(nowdate()):
            frappe.throw(_("The last service date cannot be in the future for equipment meter tracking."))
        if before and before.use_equipment_meter and getdate(self.last_service_date) < getdate(before.last_service_date):
            frappe.throw(_("The last service date cannot move backwards with equipment meter tracking."))
