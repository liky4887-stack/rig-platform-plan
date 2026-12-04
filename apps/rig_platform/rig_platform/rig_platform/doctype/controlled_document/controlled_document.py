from frappe.model.document import Document


class ControlledDocument(Document):
    """Owner-added (research item 15): procedures, equipment certificates and inspection reports with a revision, tracked by Frappe versions.
    Rows marked client-visible are the only ones the Rig Client role can read (permissions.py)."""
