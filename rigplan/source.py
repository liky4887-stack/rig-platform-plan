"""Read the review file and hand back values together with their line numbers.

Every number the tools use is read from the review file at load time, never
copied by hand. If the file changes shape, loading fails loudly instead of
silently using a stale value.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_SOURCE = Path(__file__).resolve().parent.parent / "data" / "source" / "consolidated-review-plan-v3-12.md"


class SourceError(RuntimeError):
    """The review file does not have the shape the tools expect."""


@dataclass(frozen=True)
class Row:
    line: int  # 1-based line number in the review file
    cells: tuple


@dataclass(frozen=True)
class Table:
    header: tuple
    rows: tuple
    first_line: int


_MONEY = re.compile(r"\$\s?([\d,]*\.?\d+)\s?([kKM]?)")


def money_values(text: str) -> list:
    """All dollar amounts in text, in thousands of dollars.

    "$293k" -> 293, "$1.28M" -> 1280, "$5" -> 0.005.
    """
    out = []
    for num, unit in _MONEY.findall(text):
        v = float(num.replace(",", ""))
        if unit == "M":
            v *= 1000.0
        elif unit in ("k", "K"):
            pass
        else:
            v /= 1000.0
        out.append(v)
    return out


def money_range(text: str) -> tuple:
    """First amount or first range in text, as (low, high) in $k."""
    vals = money_values(text)
    if not vals:
        raise SourceError(f"no dollar amount in {text!r}")
    if len(vals) == 1 or not re.search(r"\$[\d.,]+\s?[kM]?\s*(?:-|to)\s*\$", text):
        return (vals[0], vals[0])
    return (vals[0], vals[1])


def number(text: str) -> float:
    m = re.search(r"[\d,]*\.?\d+", text)
    if not m:
        raise SourceError(f"no number in {text!r}")
    return float(m.group(0).replace(",", ""))


class Source:
    def __init__(self, text: str, name: str = "source"):
        self.name = name
        self.lines = text.split("\n")

    @classmethod
    def load(cls, path=None) -> "Source":
        p = Path(path) if path else DEFAULT_SOURCE
        return cls(p.read_text(encoding="utf-8"), str(p))

    def line(self, n: int) -> str:
        return self.lines[n - 1]

    # sections -------------------------------------------------------
    def section(self, prefix: str) -> tuple:
        """(first_line, end_line_exclusive) of the section whose heading starts with prefix."""
        start = None
        level = 0
        for i, ln in enumerate(self.lines, 1):
            if start is None:
                if ln.startswith(prefix):
                    start = i
                    level = len(ln) - len(ln.lstrip("#"))
            else:
                if ln.startswith("#"):
                    lv = len(ln) - len(ln.lstrip("#"))
                    if lv <= level:
                        return (start, i)
        if start is None:
            raise SourceError(f"section {prefix!r} not found")
        return (start, len(self.lines) + 1)

    def grab(self, pattern: str, section: str = None, flags: int = 0):
        """First regex match (inside the section if given): (line_number, match)."""
        lo, hi = (1, len(self.lines) + 1) if section is None else self.section(section)
        rx = re.compile(pattern, flags)
        for n in range(lo, hi):
            m = rx.search(self.lines[n - 1])
            if m:
                return n, m
        raise SourceError(f"pattern {pattern!r} not found" + (f" in {section!r}" if section else ""))

    # tables ---------------------------------------------------------
    def table(self, section: str, nth: int = 0) -> Table:
        lo, hi = self.section(section)
        groups, cur = [], []
        for n in range(lo, hi):
            ln = self.lines[n - 1]
            if ln.lstrip().startswith("|"):
                cur.append((n, ln))
            elif cur:
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
        if nth >= len(groups):
            raise SourceError(f"table {nth} not found in {section!r}")
        g = groups[nth]

        def cells(ln):
            parts = [c.strip().replace("**", "") for c in ln.strip().strip("|").split("|")]
            return tuple(parts)

        header = cells(g[0][1])
        rows = []
        for n, ln in g[1:]:
            c = cells(ln)
            if all(set(x) <= set("-: ") for x in c):
                continue
            rows.append(Row(n, c))
        return Table(header, tuple(rows), g[0][0])
