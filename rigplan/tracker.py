"""Decision register, Dec 7 checklist, owner approvals, findings F1-F28 and gaps.

All items are read from the review file, each with its line number. Only the
status you set with `set_status` is stored locally, in a small JSON file.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

from .source import Source

MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WDAY = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

_DATE = re.compile(
    r"(?:(?P<wd>Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*,?\s+)?(?P<mon>Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+"
    r"(?:(?P<day>\d{1,2})(?!\d)(?:,?\s*(?P<year>\d{4}))?|(?P<myear>\d{4}))"
)

# statuses in the register that still need someone to act
NEEDS_ACTION = {"Open", "Proposed", "Checklist sent", "Template sent"}
CLOSED = {"Approved", "Done"}


@dataclass(frozen=True)
class FoundDate:
    date: dt.date
    precision: str  # "day" or "month" (month-only dates are the last day of the month)
    weekday_in_text: str  # "" when the text gives none
    year_inferred: bool


def _last_day(year: int, month: int) -> dt.date:
    nxt = dt.date(year + (month == 12), month % 12 + 1, 1)
    return nxt - dt.timedelta(days=1)


def find_dates(text: str, default_year: int) -> list:
    """Dates in text. A date without a year takes the year of the nearest earlier dated
    year in the same text, else default_year (INFERENCE, flagged by year_inferred)."""
    out = []
    year_ctx = default_year
    for m in _DATE.finditer(text):
        mon = MON.index(m.group("mon")) + 1
        if m.group("myear"):
            year_ctx = int(m.group("myear"))
            out.append(FoundDate(_last_day(year_ctx, mon), "month", "", False))
            continue
        year = m.group("year")
        if year:
            year_ctx = int(year)
        d = dt.date(year_ctx, mon, int(m.group("day")))
        out.append(FoundDate(d, "day", m.group("wd") or "", not year))
    return out


def weekday_problems(found: list) -> list:
    return [f"{f.date} is a {WDAY[f.date.weekday()]}, text says {f.weekday_in_text}"
            for f in found if f.weekday_in_text and WDAY[f.date.weekday()] != f.weekday_in_text]


@dataclass(frozen=True)
class Item:
    id: str
    kind: str  # decision | action | approval
    title: str
    who: str
    due_text: str
    due: dt.date = None
    precision: str = ""
    status: str = ""
    note: str = ""
    line: int = 0
    due_inferred_year: bool = False
    suggested: dt.date = None  # a date the reviewer suggests, not a plan deadline


@dataclass(frozen=True)
class Finding:
    id: str
    severity: str
    title: str
    where: str
    line: int


class Review:
    def __init__(self, src: Source):
        self.src = src
        _, m = src.grab(r"Reviewed (?:\w+), ([A-Z][a-z]+) (\d+), (\d{4})")
        self.review_year = int(m.group(3))
        self.review_date = dt.date(self.review_year, MON.index(m.group(1)[:3]) + 1, int(m.group(2)))
        self.decisions = self._decisions()
        self.actions = self._actions()
        self.approvals = self._approvals()
        self.findings = self._findings()
        self.gaps = self._gaps()

    # --- parsing -----------------------------------------------------------
    def _decisions(self) -> list:
        out = []
        for r in self.src.table("### 2.16 Decision register", 0).rows:
            did, title, who, dl, status = r.cells[:5]
            found = find_dates(dl, self.review_year)
            first = found[0] if found else None
            base, _, rest = status.partition(". ")
            out.append(Item(did, "decision", title, who, dl, first.date if first else None,
                            first.precision if first else "", base.strip(), rest.strip(), r.line,
                            bool(first and first.year_inferred)))
        return out

    def _actions(self) -> list:
        out = []
        t = self.src.table("### Actions before Dec 8", 0)
        for i, r in enumerate(t.rows, 1):
            act, who, by = r.cells[:3]
            found = find_dates(by, self.review_year)
            suggested = None
            due = None
            if "suggest" in by and found:
                suggested = found[-1].date
            elif found:
                due = found[-1].date if "by" in by.lower() and len(found) > 1 else found[0].date
            out.append(Item(f"C{i}", "action", act, who, by, due, "day" if due else "", "Open", "", r.line,
                            bool(found and found[0].year_inferred), suggested))
        return out

    def _approvals(self) -> list:
        lo, hi = self.src.section("### Needs the owner's yes")
        out = []
        for n in range(lo, hi):
            m = re.match(r"(\d+)\. (.*)", self.src.line(n))
            if m:
                text = m.group(2).replace("**", "")
                out.append(Item(f"A{m.group(1)}", "approval", text, "Owner", text, None, "", "Open", "", n))
        return out

    def _findings(self) -> list:
        lo, hi = self.src.section("## 4. Reviewer findings")
        sev = None
        out = []
        for n in range(lo, hi):
            ln = self.src.line(n)
            h = re.match(r"### (High|Medium|Low)\s*$", ln)
            if h:
                sev = h.group(1)
                continue
            if ln.startswith("### What I re-verified"):
                break
            m = re.match(r"(?:- )?\*\*(F\d+b?)\. (.*?)\*\*(.*)", ln)
            if m and sev:
                title, rest = m.group(2), m.group(3).strip()
                wm = re.search(r"Where: (.*?)(?:\.\s|\.$|$)", rest)
                out.append(Finding(m.group(1), sev, title.rstrip("."), wm.group(1) if wm else rest[:160], n))
        return out

    def _gaps(self) -> list:
        lo, hi = self.src.section("## 6. Gaps")
        return [(n, self.src.line(n)[2:].strip()) for n in range(lo, hi) if self.src.line(n).startswith("- ")]

    # --- checks --------------------------------------------------------------
    def check(self) -> list:
        bad = []
        ids = [d.id for d in self.decisions]
        want = [f"D{i}" for i in range(1, 18)]
        if ids != want:
            bad.append(f"decision ids {ids} differ from D1..D17")
        for d in self.decisions + self.actions:
            found = find_dates(d.due_text, self.review_year)
            for p in weekday_problems(found):
                bad.append(f"{d.id} line {d.line}: {p}")
        counts = {s: sum(1 for f in self.findings if f.severity == s) for s in ("High", "Medium", "Low")}
        _, m = self.src.grab(r"\*\*High \((\d+)\):\*\*")
        _, mm = self.src.grab(r"\*\*Medium \((\d+)\):\*\*")
        _, ml = self.src.grab(r"\*\*Low \((\d+)\):\*\*")
        stated = {"High": int(m.group(1)), "Medium": int(mm.group(1)), "Low": int(ml.group(1))}
        # the review counts F13b inside Medium
        for s in stated:
            if counts[s] != stated[s]:
                bad.append(f"{s} findings: parsed {counts[s]}, review says {stated[s]}")
        return bad

    # --- state ---------------------------------------------------------------
    def all_items(self) -> list:
        return self.decisions + self.actions + self.approvals

    def item(self, item_id: str) -> Item:
        for i in self.all_items():
            if i.id == item_id:
                return i
        raise KeyError(item_id)


def load_state(path) -> dict:
    p = Path(path)
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def set_status(path, item_id: str, status: str, note: str = "", when: dt.datetime = None) -> dict:
    """Record a status change locally. The review file is never edited."""
    state = load_state(path)
    when = when or dt.datetime.now(dt.timezone.utc)
    state.setdefault(item_id, []).append({"status": status, "note": note, "at": when.isoformat(timespec="seconds")})
    Path(path).write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return state


def current(item: Item, state: dict) -> Item:
    hist = state.get(item.id)
    if not hist:
        return item
    last = hist[-1]
    return replace(item, status=last["status"], note=last["note"] or item.note)


def due_list(items: list, state: dict, as_of: dt.date, within_days: int = 7) -> list:
    """Items that need action, are overdue, or fall due within the window, soonest first."""
    rows = []
    for it in items:
        it = current(it, state)
        if it.status in CLOSED or it.due is None:
            continue
        if it.status not in NEEDS_ACTION and it.kind == "decision":
            continue
        days = (it.due - as_of).days
        if days <= within_days:
            rows.append((days, it))
    rows.sort(key=lambda x: (x[0], x[1].id))
    return rows
