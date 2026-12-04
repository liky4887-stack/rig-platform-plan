"""R1 gate checklist and wave planner (rules: gate_*, waves, wave1_mix).

Thresholds come from D10, which is OPEN in the review. The gate therefore takes measured
results as inputs and never decides a threshold itself.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from . import status as st

GATE_DAYS_OF_REPORTS = 28  # "the last four weeks in a row"
OFFLINE_DAYS = 7            # "seven days offline with no loss"


def consecutive_report_days(report_dates, end: dt.date, days: int = GATE_DAYS_OF_REPORTS) -> bool:
    """True if there is a daily report in the system on each of the `days` days ending at `end`."""
    have = set(report_dates)
    return all((end - dt.timedelta(days=i)) in have for i in range(days))


def offline_ok(days_offline: float, records_lost: int) -> bool:
    return days_offline >= OFFLINE_DAYS and records_lost == 0


@dataclass(frozen=True)
class GateResult:
    passed: bool
    items: dict  # criterion -> True / False / None (None = not measured yet)

    @property
    def missing(self) -> list:
        return [k for k, v in self.items.items() if v is None]

    @property
    def failed(self) -> list:
        return [k for k, v in self.items.items() if v is False]


R1_CRITERIA = (
    "all_of_r1_used_daily_on_pilot_rig",
    "daily_reports_last_four_weeks",
    "billing_parallel_run_within_d10",
    "seven_days_offline_no_loss",
    "performance_targets_met",
    "fleet_reports_show_all_12_rigs",
)


def r1_gate(measured: dict) -> GateResult:
    """measured: criterion -> bool or None. Unknown criteria are refused. Passed only if every item is True.

    The owner's signature is separate (every gate needs it, review rule "Every release has a gate") and is not modelled here.
    """
    extra = set(measured) - set(R1_CRITERIA)
    if extra:
        raise ValueError(f"unknown gate criteria: {sorted(extra)}")
    items = {c: measured.get(c) for c in R1_CRITERIA}
    return GateResult(all(v is True for v in items.values()), items)


def plan_waves(rig_statuses: dict, pilot_rig: str, waves=(3, 4, 4), wave1_mix=(2, 1)) -> list:
    """Split the fleet into the review's waves after the pilot rig.

    Wave 1: two operating plus one non-operating rig. Wave 2: the remaining operating rigs. Wave 3: the rest.
    Raises if the counts do not fit the review's 3 + 4 + 4 (finding F21).
    Rig order inside a group follows sorted rig id, so the result is repeatable.
    """
    for s in rig_statuses.values():
        st.validate_status(s)
    if pilot_rig not in rig_statuses:
        raise ValueError("pilot rig is not in the fleet")
    rest = {r: s for r, s in rig_statuses.items() if r != pilot_rig}
    op = sorted(r for r, s in rest.items() if s == st.OPERATING)
    non = sorted(r for r, s in rest.items() if s != st.OPERATING)
    w1 = op[: wave1_mix[0]] + non[: wave1_mix[1]]
    w2 = op[wave1_mix[0]:]
    w3 = non[wave1_mix[1]:]
    got = (len(w1), len(w2), len(w3))
    if got != tuple(waves):
        raise ValueError(f"waves would be {got}, the review needs {tuple(waves)}")
    return [w1, w2, w3]
