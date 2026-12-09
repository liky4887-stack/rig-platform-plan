from frappe.model.document import Document


class CrewMember(Document):
    """Owner's sketch (2026-12-03, received 2026-12-09): the rigs tree shows crew split into on board and off rig.
    The rig link is the person's home rig (always set); the on board / off rig split comes from the status field
    (main's decision, 2026-12-09). Data entered by people; automation only reads it."""
