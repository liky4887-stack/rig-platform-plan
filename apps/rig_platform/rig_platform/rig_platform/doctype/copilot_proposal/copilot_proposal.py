"""Copilot proposals. AI proposes, people approve; nobody approves their own (review L49, L112)."""
import frappe
from frappe.model.document import Document

from rig_platform.logic import proposals as logic


class CopilotProposal(Document):
    def validate(self):
        sources = [s for s in (self.source_records or "").splitlines() if s.strip()]
        if self.is_new():
            # server stamps who asked; any client-supplied value is overwritten
            self.requester = frappe.session.user
            self.status = "Pending"
            self.approver = None
            logic.create(self.name or "new", frappe.session.user, self.proposal_text, bool(self.ai_drafted), sources)
            return
        before = self.get_doc_before_save()
        if before and self.requester != before.requester:
            frappe.throw(_msg("The requester cannot be changed"))
        if before and before.status == "Pending" and self.status in ("Approved", "Rejected"):
            self.approver = frappe.session.user
            p = logic.Proposal(self.name, self.requester, self.proposal_text, bool(self.ai_drafted), tuple(sources))
            try:
                logic.approve(p, frappe.session.user) if self.status == "Approved" else logic.reject(p, frappe.session.user)
            except logic.ProposalError as e:
                frappe.throw(_msg(str(e)), frappe.PermissionError)
        elif before and before.status != "Pending" and self.status != before.status:
            frappe.throw(_msg("A decided proposal cannot change status"))


def _msg(text):
    import frappe

    from rig_platform.logic.messages import translate

    return translate(text, getattr(frappe.local, "lang", "ar") or "ar")
