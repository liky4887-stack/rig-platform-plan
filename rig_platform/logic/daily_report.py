"""Daily report checks, following the public IADC DDR Plus structure (see docs/SOURCES.md).

Source for the field structure: IADC DDR Plus schema guide, section 4 (header, tour details, time log,
daywork time summary, crew on board, days since last lost time accident). The guide says Total Daywork has
no mapping and "can be calculated" from the four hours fields. It lists 34 main operation codes. The code
names are IADC's and are not embedded here (see docs/SOURCES.md, licence note).
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

MIN_OPERATION_CODE = 1
MAX_OPERATION_CODE = 34  # "34 Operation codes" in the DDR Plus guide
TOURS = ("Tour 1", "Tour 2", "Tour 3")  # "Standard naming applied as the tour's name" in the guide


class ReportError(ValueError):
    pass


@dataclass(frozen=True)
class Activity:
    start: dt.datetime
    end: dt.datetime
    operation_code: int
    remarks: str = ""

    @property
    def hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600.0


def total_daywork(hours_contractor_dp: float, hours_operator_dp: float, hours_without_dp: float, hours_standby: float) -> float:
    """Total Daywork = the four hours fields added (derived, not entered)."""
    vals = (hours_contractor_dp, hours_operator_dp, hours_without_dp, hours_standby)
    if any((v or 0) < 0 for v in vals):
        raise ReportError("hours cannot be negative")
    return float(sum(v or 0 for v in vals))


def check_time_log(activities, tour_start: dt.datetime, tour_end: dt.datetime) -> list:
    """Problems with the time log, [] if none: each entry inside the tour, in order, not overlapping, with a valid code."""
    if tour_end <= tour_start:
        return ["tour end must be after tour start"]
    problems = []
    prev_end = None
    for i, a in enumerate(sorted(activities, key=lambda a: a.start), 1):
        if a.end <= a.start:
            problems.append(f"activity {i}: end must be after start")
        if a.start < tour_start or a.end > tour_end:
            problems.append(f"activity {i}: outside the tour window")
        if not (MIN_OPERATION_CODE <= int(a.operation_code) <= MAX_OPERATION_CODE):
            problems.append(f"activity {i}: operation code {a.operation_code} is not {MIN_OPERATION_CODE}-{MAX_OPERATION_CODE}")
        if prev_end is not None and a.start < prev_end:
            problems.append(f"activity {i}: overlaps the one before")
        prev_end = a.end if prev_end is None else max(prev_end, a.end)
    return problems


def logged_hours(activities) -> float:
    return sum(a.hours for a in activities)


def check_crew(rows) -> list:
    """rows: dicts with position, name, hours. Hours must be 0 to 24 per person per tour."""
    problems = []
    for i, r in enumerate(rows, 1):
        h = r.get("hours") or 0
        if h < 0 or h > 24:
            problems.append(f"crew row {i}: hours {h} outside 0-24")
        if not (r.get("name") or "").strip():
            problems.append(f"crew row {i}: name is empty")
    return problems


def check_tour(tour: str) -> str:
    if tour not in TOURS:
        raise ReportError(f"{tour!r} is not one of {TOURS}")
    return tour
