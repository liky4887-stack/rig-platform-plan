"""Block generic Desk/REST edits, cancellation, and deletion of workflow records."""
import frappe
from frappe import _
from frappe.model.document import Document

# An HTTP document payload cannot construct this process-local object.
WORKFLOW_WRITE = object()


def _locked():
    frappe.throw(_("Use the rig maintenance workflow. Posted records can only be corrected by a reversal."), frappe.PermissionError)


class MaintenanceRecord(Document):
    def validate(self):
        if self.flags.maintenance_write is not WORKFLOW_WRITE:
            _locked()

    def before_update_after_submit(self):
        _locked()

    def before_cancel(self):
        _locked()

    def on_trash(self):
        _locked()

    def before_rename(self, old, new, merge=False):
        _locked()


def protect_stock_entry(doc, method=None, *args, **kwargs):
    for doctype in ("Rig Maintenance Order", "Rig Maintenance Reversal"):
        if frappe.db.exists(doctype, {"stock_entry": doc.name}):
            _locked()
