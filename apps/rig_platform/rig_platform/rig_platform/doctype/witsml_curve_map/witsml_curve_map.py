from frappe.model.document import Document


class WITSMLCurveMap(Document):
    """Owner-added (research item 13): which WITSML curve name feeds which platform field. Read only use: the preview shows the mapped values, nothing is written to reports."""
