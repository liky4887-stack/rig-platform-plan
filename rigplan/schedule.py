"""Schedule checker: month numbers, R4 dates (F2), pilot windows (F3), waves, slip cost.

Month 1 is February 2027 (review, section 2.3). Every input is read from the review file.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .source import Source

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SECTION = "### 2.3 Release phasing and schedule"


def month_index(year: int, month: int) -> int:
    return year * 12 + (month - 1)


def label(year: int, month: int) -> str:
    return f"{MONTHS[month - 1]} {year}"


@dataclass(frozen=True)
class SchedRow:
    start: int
    end: int
    dates: str
    work: str
    line: int


class Schedule:
    def __init__(self, src: Source):
        self.src = src
        ln, m = src.grab(r"Kickoff is ([A-Z][a-z]+) (\d{4}), which is month 1", SECTION)
        self.kickoff_line = ln
        self.kick_month = MONTHS.index(m.group(1)[:3]) + 1
        self.kick_year = int(m.group(2))
        self.rows = []
        for r in src.table(SECTION, 0).rows:
            m = re.fullmatch(r"(\d+)(?:-(\d+))?", r.cells[0])
            if not m:
                raise ValueError(f"bad months cell {r.cells[0]!r} on line {r.line}")
            a = int(m.group(1))
            b = int(m.group(2) or a)
            self.rows.append(SchedRow(a, b, r.cells[1], r.cells[2], r.line))

    def ym(self, n: int) -> tuple:
        """Calendar (year, month) of schedule month n."""
        total = month_index(self.kick_year, self.kick_month) + (n - 1)
        return (total // 12, total % 12 + 1)

    def label(self, n: int) -> str:
        return label(*self.ym(n))

    def range_label(self, a: int, b: int) -> str:
        (y1, m1), (y2, m2) = self.ym(a), self.ym(b)
        if (y1, m1) == (y2, m2):
            return label(y1, m1)
        if y1 == y2:
            return f"{MONTHS[m1 - 1]}-{MONTHS[m2 - 1]} {y1}"
        return f"{label(y1, m1)}-{label(y2, m2)}"

    def check_months(self) -> list:
        """Each row's date text against its month numbers. [] means all rows match."""
        bad = []
        for r in self.rows:
            want = self.range_label(r.start, r.end)
            if want != r.dates:
                bad.append(f"line {r.line}: months {r.start}-{r.end} are {want}, file says {r.dates}")
        last = max(r.end for r in self.rows)
        stated = int(self.src.grab(r"for all (\d+) months", SECTION)[1].group(1))
        if last != stated:
            bad.append(f"schedule ends at month {last}, file says {stated} months")
        return bad

    def row(self, needle: str) -> SchedRow:
        hits = [r for r in self.rows if needle in r.work]
        if not hits:
            raise ValueError(f"no schedule row contains {needle!r}")
        return hits[0]

    # --- R4 (finding F2) ---------------------------------------------------
    def r4(self) -> dict:
        ln, m = self.src.grab(r"anchors R4 at (\d+) months after the R1 pilot")
        lag = int(m.group(1))
        r1_pilot = self.row("R1 pilot on one rig").start
        r1_last_wave = self.row("R1 waves").end
        r1b_pilot = self.row("R1b pilot").start
        r1b_fleet = self.row("R1b to the fleet").end
        out = {
            "lag_months": lag,
            "lag_line": ln,
            "plan_pilot": r1_pilot + lag,
            "plan_fleet": r1_last_wave + lag,
            "fixed_pilot": r1b_pilot + lag,
            "fixed_fleet": r1b_fleet + lag,
        }
        for k in ("plan_pilot", "plan_fleet", "fixed_pilot", "fixed_fleet"):
            out[k + "_label"] = self.label(out[k])
        out["delay_pilot"] = out["fixed_pilot"] - out["plan_pilot"]
        out["delay_fleet"] = out["fixed_fleet"] - out["plan_fleet"]
        # the review's corrected dates, as written
        ln2, m2 = self.src.grab(r"Corrected dates: around \*\*([A-Za-z]+ \d{4})\*\* on the pilot rig and around \*\*([A-Za-z]+ \d{4})\*\* fleet-wide")
        out["stated_fixed"] = (m2.group(1), m2.group(2))
        out["stated_line"] = ln2
        ln3, m3 = self.src.grab(r'"Pilot-rig insights from about late (\d{4}), fleet history around ([A-Za-z]+ \d{4})"')
        out["stated_plan"] = (m3.group(1), m3.group(2))
        out["plan_line"] = ln3
        # The review writes "around August 2030" for the plan's fleet date; the 24-month rule gives one month earlier.
        sy, sm = out["stated_plan"][1].split()
        stated_idx = month_index(int(sm), MONTHS.index(sy[:3]) + 1)
        out["plan_fleet_stated_gap_months"] = stated_idx - month_index(*self.ym(out["plan_fleet"]))
        return out

    def check_r4(self) -> list:
        o = self.r4()
        bad = []
        short = tuple(f"{x.split()[0][:3]} {x.split()[1]}" for x in o["stated_fixed"])
        if (o["fixed_pilot_label"], o["fixed_fleet_label"]) != short:
            bad.append(f"R4 corrected dates: computed {o['fixed_pilot_label']} / {o['fixed_fleet_label']}, file says {o['stated_fixed']}")
        # the plan's own "about late 2029": the computed pilot date must fall in that year
        if str(self.ym(o["plan_pilot"])[0]) != o["stated_plan"][0]:
            bad.append(f"R4 plan pilot year: computed {o['plan_pilot_label']}, file says late {o['stated_plan'][0]}")
        return bad

    # --- pilots (finding F3) ---------------------------------------------------
    def pilots(self) -> dict:
        ln, m = self.src.grab(r"R2 is built and piloted inside (\w+) months \(months (\d+) to (\d+)\)\. R3 is built and piloted inside (\w+) \(months (\d+) to (\d+)\)")
        words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
        r2_stated, r3_stated = words[m.group(1)], words[m.group(4)]
        r2_row = self.row("R2 built and piloted")
        r3_row = self.row("R3 built (after the IEC 62443 review)")
        # R2 window is months 23-27 (row of R1b/R2), R3 window is the whole row 28-30
        r2 = (int(m.group(2)), int(m.group(3)))
        r3 = (int(m.group(5)), int(m.group(6)))
        pilot_row = self.row("R1b pilot")
        r1b_pilot_len = pilot_row.end - pilot_row.start + 1
        return {
            "line": ln,
            "r2_window": r2[1] - r2[0] + 1,
            "r3_window": r3[1] - r3[0] + 1,
            "r2_stated": r2_stated,
            "r3_stated": r3_stated,
            "r2_rows_match": (r2_row.start, r2_row.end) == r2,
            "r3_rows_match": (r3_row.start, r3_row.end) == r3,
            "pilot_len": r1b_pilot_len,
            # INFERENCE: months left for building = window less a full pilot. The review does not say how long a build takes (OPEN).
            "r2_build_months_left": r2[1] - r2[0] + 1 - r1b_pilot_len,
            "r3_build_months_left": r3[1] - r3[0] + 1 - r1b_pilot_len,
        }

    def check_pilots(self) -> list:
        p = self.pilots()
        bad = []
        if p["r2_window"] != p["r2_stated"]:
            bad.append(f"R2 window is {p['r2_window']} months, file says {p['r2_stated']}")
        if p["r3_window"] != p["r3_stated"]:
            bad.append(f"R3 window is {p['r3_window']} months, file says {p['r3_stated']}")
        if not (p["r2_rows_match"] and p["r3_rows_match"]):
            bad.append("R2/R3 month ranges in the F3 text differ from the schedule rows")
        return bad

    def r3_slip(self, slip_months: int) -> dict:
        """Where the R3 rollout ends if the R3 gate slips (review F3 option b says: about May 2030 for gate month 33-34)."""
        end = self.row("R3 to the fleet").end + slip_months
        return {"slip": slip_months, "rollout_end_month": end, "rollout_end": self.label(end)}

    # --- waves (finding F21) ---------------------------------------------------
    def waves(self) -> dict:
        ln, m = self.src.grab(r"Of the twelve rigs, seven are operating and five are not")
        rigs, op = 12, 7
        nonop = rigs - op
        _, w = self.src.grab(r"Wave 1 has two operating rigs and one non-operating rig")
        w1_op, w1_non = 2, 1
        _, s = self.src.grab(r"R1 waves: 3 \+ 4 \+ 4 = 11 rigs")
        waves = (3, 4, 4)
        _, f = self.src.grab(r"four operating and four non-operating rigs remain")
        # The review's own remaining counts only work if the pilot rig is operating (INFERENCE).
        rem_op = op - 1 - w1_op
        return {
            "rigs": rigs, "operating": op, "waves": waves, "wave1": (w1_op, w1_non),
            "after_pilot_and_wave1": (rem_op, nonop - w1_non),
            "stated_remaining": (4, 4),
            "total_in_waves": sum(waves),
            "plus_pilot_rig": sum(waves) + 1,
            "line": ln,
        }

    def check_waves(self) -> list:
        w = self.waves()
        bad = []
        if w["after_pilot_and_wave1"] != w["stated_remaining"]:
            bad.append(f"remaining after pilot and wave 1: computed {w['after_pilot_and_wave1']}, file says {w['stated_remaining']}")
        if w["plus_pilot_rig"] != w["rigs"]:
            bad.append(f"waves + pilot rig = {w['plus_pilot_rig']}, expected {w['rigs']}")
        if w["waves"][1] != w["stated_remaining"][0]:
            bad.append("wave 2 size differs from the remaining operating rigs")
        return bad

    def check_all(self) -> list:
        return self.check_months() + self.check_r4() + self.check_pilots() + self.check_waves()
