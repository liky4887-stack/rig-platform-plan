from frappe.model.document import Document


class AutomationReport(Document):
    """Written only by the scheduler jobs (jobs.py). Roles can read it, nobody creates it by hand."""
