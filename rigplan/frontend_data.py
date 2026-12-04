"""Writes the schedule JSON the web UI shows, from the review (never typed by hand). Run: python -m rigplan.frontend_data"""
import json
from pathlib import Path

from .schedule import Schedule
from .source import Source

OUT = Path(__file__).resolve().parent.parent / "apps" / "rig_platform" / "rig_platform" / "public" / "data" / "schedule.json"


def build() -> dict:
    s = Schedule(Source.load())
    last = max(r.end for r in s.rows)
    return {
        "source": "data/source/consolidated-review-plan-v3-12.md",
        "months": last,
        "kick_year": s.kick_year,
        "kick_month": s.kick_month,
        "first_label": s.label(1),
        "last_label": s.label(last),
        "rows": [{"start": r.start, "end": r.end, "dates": r.dates, "work": r.work, "line": r.line} for r in s.rows],
    }


def render() -> str:
    return json.dumps(build(), indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf-8")
