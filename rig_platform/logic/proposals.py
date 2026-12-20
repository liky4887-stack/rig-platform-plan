"""Copilot proposals (rules: no_self_approval, server_stamps_requester, ai_drafted_marked, sources_on_approval_screen)."""
from __future__ import annotations

from dataclasses import dataclass, field, replace


class ProposalError(PermissionError):
    pass


@dataclass(frozen=True)
class Proposal:
    id: str
    requester: str  # stamped by the server from the session user, never taken from the client
    text: str
    ai_drafted: bool
    sources: tuple = ()
    status: str = "Pending"
    approver: str = ""


def create(proposal_id: str, session_user: str, text: str, ai_drafted: bool, sources=(), claimed_requester: str = None) -> Proposal:
    """Create a proposal. The requester is the session user. A client-supplied requester that differs is refused."""
    if not session_user:
        raise ProposalError("no session user")
    if claimed_requester is not None and claimed_requester != session_user:
        raise ProposalError("requester is set by the server; a different requester was supplied")
    if ai_drafted and not sources:
        raise ProposalError("an AI-drafted proposal must carry its source records")
    return Proposal(proposal_id, session_user, text, ai_drafted, tuple(sources))


def approve(p: Proposal, approver: str) -> Proposal:
    if p.status != "Pending":
        raise ProposalError(f"proposal is {p.status}, not Pending")
    if not approver:
        raise ProposalError("no approver")
    if approver == p.requester:
        raise ProposalError("no one can approve their own proposal")
    return replace(p, status="Approved", approver=approver)


def reject(p: Proposal, approver: str) -> Proposal:
    if p.status != "Pending":
        raise ProposalError(f"proposal is {p.status}, not Pending")
    return replace(p, status="Rejected", approver=approver)


def approval_screen(p: Proposal) -> dict:
    """What the approver sees: the AI-drafted mark and the source records."""
    return {"id": p.id, "text": p.text, "requested_by": p.requester, "ai_drafted": p.ai_drafted, "sources": list(p.sources)}
