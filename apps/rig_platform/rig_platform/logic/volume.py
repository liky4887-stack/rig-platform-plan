"""Row-count arithmetic for the daily report data. The review gives 12 rigs (L42) and 37 months (schedule).
Tours per day, activities per tour and crew per tour are NOT in the review: they are required inputs, with no defaults."""
from __future__ import annotations


def report_rows(rigs: int, days: int, tours_per_day: int, activities_per_tour: int, crew_per_tour: int) -> dict:
    for name, v in (("rigs", rigs), ("days", days), ("tours_per_day", tours_per_day), ("activities_per_tour", activities_per_tour), ("crew_per_tour", crew_per_tour)):
        if v < 0:
            raise ValueError(f"{name} cannot be negative")
    reports = rigs * days * tours_per_day
    return {"reports": reports, "activity_rows": reports * activities_per_tour, "crew_rows": reports * crew_per_tour, "total_rows": reports * (1 + activities_per_tour + crew_per_tour)}
