"""Rig status and hours (rules: three_statuses, hours_by_person_and_tier, billable_hours_summary).

Rate tier names and rates are OPEN in the review, so tiers are plain strings supplied by the
caller and rates are optional inputs. Nothing here invents a tier or a rate.
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict
from dataclasses import dataclass

OPERATING = "Operating"
PREPARING = "Being prepared"
IDLE = "Idle"
STATUSES = (OPERATING, PREPARING, IDLE)


class StatusError(ValueError):
    pass


@dataclass(frozen=True)
class StatusChange:
    rig: str
    status: str
    at: dt.datetime


def validate_status(status: str) -> str:
    if status not in STATUSES:
        raise StatusError(f"{status!r} is not one of {STATUSES}")
    return status


def current_status(changes, rig: str, at: dt.datetime):
    """The rig's status at a moment: its latest change at or before it, or None before the first change."""
    last = None
    for c in sorted((c for c in changes if c.rig == rig), key=lambda c: c.at):
        validate_status(c.status)
        if c.at <= at:
            last = c
    return last.status if last else None


def hours_by_status(changes, rig: str, start: dt.datetime, end: dt.datetime) -> dict:
    """Hours the rig spent in each status inside [start, end). Time before the first change is not counted."""
    if end <= start:
        raise StatusError("end must be after start")
    own = sorted((c for c in changes if c.rig == rig), key=lambda c: c.at)
    for c in own:
        validate_status(c.status)
    out = {s: 0.0 for s in STATUSES}
    for i, c in enumerate(own):
        seg_start = max(c.at, start)
        seg_end = min(own[i + 1].at if i + 1 < len(own) else end, end)
        if seg_end > seg_start:
            out[c.status] += (seg_end - seg_start).total_seconds() / 3600.0
    return out


@dataclass(frozen=True)
class HoursEntry:
    rig: str
    person: str
    tier: str
    hours: float
    date: dt.date


def billable_summary(entries, rates: dict = None) -> dict:
    """Hours per (rig, tier) and per (rig, person). With rates {tier: amount per hour}, also an amount per rig and tier.

    A tier with no rate gets hours only; the function never assumes a rate.
    """
    by_tier = defaultdict(float)
    by_person = defaultdict(float)
    for e in entries:
        if e.hours < 0:
            raise StatusError(f"negative hours for {e.person} on {e.rig}")
        by_tier[(e.rig, e.tier)] += e.hours
        by_person[(e.rig, e.person)] += e.hours
    out = {"hours_by_rig_tier": dict(by_tier), "hours_by_rig_person": dict(by_person)}
    if rates is not None:
        out["amount_by_rig_tier"] = {k: v * rates[k[1]] for k, v in by_tier.items() if k[1] in rates}
        out["tiers_without_rate"] = sorted({k[1] for k in by_tier if k[1] not in rates})
    return out


def fleet_view(statuses: dict, expected_rigs: int = 12) -> dict:
    """Counts per status for the fleet view. statuses: {rig_id: status}. The review says 12 rigs (rule twelve_rigs)."""
    for s in statuses.values():
        validate_status(s)
    counts = {s: 0 for s in STATUSES}
    for s in statuses.values():
        counts[s] += 1
    return {"total": len(statuses), "complete": len(statuses) == expected_rigs, "counts": counts}
