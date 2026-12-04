"""Cost model: reproduces the review's like-for-like comparison and finding F1.

Source of every input: the budget section (2.14) of the review file. Amounts are
in thousands of US dollars. Scenario 0 is LOW, scenario 1 is HIGH.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from .source import Source, money_range, money_values, number

SCEN = ("LOW", "HIGH")
BUDGET = "### 2.14 Budget"


@dataclass(frozen=True)
class CostRow:
    n: int
    name: str
    inhouse: tuple
    external: tuple
    line: int


def _amt(text: str) -> tuple:
    """A cell's amount range; the review writes "none" for the external reserve."""
    if text.strip().lower() == "none":
        return (0.0, 0.0)
    return money_range(text)


def _was(text: str):
    """The "(was $a-$b)" pair in a cell, or None."""
    if "was" not in text:
        return None
    tail = text.split("was", 1)[1]
    v = money_values(tail)
    return (v[0], v[1]) if len(v) >= 2 else None


class CostModel:
    def __init__(self, src: Source):
        self.src = src
        t = src.table(BUDGET, 1)
        self.rows = []
        self.stated = {}
        self.was = {}
        for r in t.rows:
            label, ih, ex = r.cells[0], r.cells[1], r.cells[2]
            head = label.split(" ", 1)
            if head[0].isdigit():
                self.rows.append(CostRow(int(head[0]), head[1], _amt(ih), _amt(ex), r.line))
                if int(head[0]) == 9:
                    self.was["owners_row_v312"] = _was(ih)
            elif label.startswith("Total before buffer"):
                self.stated["before"] = (_amt(ih), _amt(ex), r.line)
                self.was["before_v312"] = _was(ih)
            elif label.startswith("With "):
                self.stated["buffered"] = (_amt(ih), _amt(ex), r.line)
                self.was["buffered_v312"] = _was(ih)
            elif label.startswith("MID"):
                self.stated["mid"] = (money_range(ih)[0], money_range(ex)[0], r.line)
        if len(self.rows) != 13:
            raise ValueError(f"expected 13 cost rows, found {len(self.rows)}")
        # scalar inputs, each read with its line number
        self.buffer_line, m = src.grab(r"With (\d+)% buffer", BUDGET)
        self.buffer = int(m.group(1)) / 100.0
        self.lines = {}
        ln, m = src.grab(r"\*\*Owner rate:\*\* \$([\d.]+)k to \$([\d.]+)k a person-year is ([\d,]+) paid hours at \$(\d+) to \$(\d+)", BUDGET)
        self.assumed = (float(m.group(1)), float(m.group(2)))
        self.owner_hours = number(m.group(3))
        self.owner_rate = (float(m.group(4)), float(m.group(5)))
        self.lines["owner_rate"] = ln
        ln, m = src.grab(r"Owners are priced from February 2027 to February 2030, (\d+) months", BUDGET)
        self.months = int(m.group(1))
        self.lines["months"] = ln
        ln, m = src.grab(r"two named senior Frappe technical owners", "### 2.13")
        self.owners = 2  # the word "two" in the matched line
        self.lines["owners"] = ln
        self.owner_row = next(r for r in self.rows if r.name.startswith("Owners"))
        self.reserve_row = next(r for r in self.rows if r.name.startswith("Reserve"))

    # --- derived quantities --------------------------------------------
    @property
    def person_years(self) -> float:
        return self.owners * self.months / 12.0

    def total_before(self, path: str, s: int, owner_total=None) -> float:
        tot = 0.0
        for r in self.rows:
            v = getattr(r, path)[s]
            if r is self.owner_row and path == "inhouse" and owner_total is not None:
                v = owner_total
            tot += v
        return tot

    def total_buffered(self, path: str, s: int, owner_total=None) -> float:
        """15% on every row, reserve added after the buffer (review, line "With 15% buffer")."""
        tot = 0.0
        for r in self.rows:
            v = getattr(r, path)[s]
            if r is self.owner_row and path == "inhouse" and owner_total is not None:
                v = owner_total
            tot += v if r is self.reserve_row else v * (1 + self.buffer)
        return tot

    def gap(self, s: int, owner_total=None) -> float:
        """External minus in-house, buffered, with the reserve. Positive: in-house is cheaper."""
        return self.total_buffered("external", s) - self.total_buffered("inhouse", s, owner_total)

    def break_even_per_owner_year(self, s: int) -> float:
        """Cost per owner-year at which in-house stops being cheaper (finding F1)."""
        return (self.owner_row.inhouse[s] + self.gap(s) / (1 + self.buffer)) / self.person_years

    def pct_cheaper(self, s: int, with_reserve: bool) -> float:
        if with_reserve:
            ih, ex = self.total_buffered("inhouse", s), self.total_buffered("external", s)
        else:
            ih = self.total_before("inhouse", s) - self.reserve_row.inhouse[s]
            ex = self.total_before("external", s)
        return 1 - ih / ex

    def mid(self, path: str) -> float:
        return (self.total_buffered(path, 0) + self.total_buffered(path, 1)) / 2

    def worst_case(self, s: int) -> float:
        """External buffered plus one year of two owners' salaries (review line "Worst case")."""
        return self.total_buffered("external", s) + self.owners * self.assumed[s]

    # --- tests against the shortlist ---------------------------------------
    def evaluate_asks(self, annual_costs, months=None):
        """Replace row 9 with the shortlist's real annual cost per owner.

        annual_costs: one fully loaded annual USD amount per owner, in dollars.
        The review says the shortlist's asks replace the rate card (F1). Whether an ask
        includes employer costs is for the build lead to state (OPEN in the review).
        """
        months = months or self.months
        owner_total = sum(annual_costs) / 1000.0 * months / 12.0
        out = []
        for s, name in enumerate(SCEN):
            g = self.gap(s, owner_total)
            out.append({
                "scenario": name,
                "owner_row_k": round(owner_total, 1),
                "inhouse_buffered_k": round(self.total_buffered("inhouse", s, owner_total), 1),
                "external_buffered_k": round(self.total_buffered("external", s), 1),
                "gap_k": round(g, 1),
                "verdict": "in-house cheaper" if g > 0 else "external cheaper",
            })
        return out

    def slip_cost_per_month(self) -> tuple:
        """Owners plus PM, per month of slip, before buffer (finding F13)."""
        pm = money_range(self._pm_cell())
        pm_months = int(number(self._pm_months()))
        lo = self.owners * self.assumed[0] / 12 + pm[0] / pm_months
        hi = self.owners * self.assumed[1] / 12 + pm[1] / pm_months
        return (lo, hi)

    def _pm_cell(self):
        t = self.src.table(BUDGET, 0)
        r = next(x for x in t.rows if x.cells[0].startswith("PM"))
        return r.cells[2]

    def _pm_months(self):
        t = self.src.table(BUDGET, 0)
        r = next(x for x in t.rows if x.cells[0].startswith("PM"))
        import re
        return re.search(r"(\d+) months", r.cells[0]).group(1)

    # --- checks against the review's own stated figures -------------------
    def check(self, tol: float = 5.0) -> list:
        """Return a list of mismatches between recomputed and stated figures ([] means all match).

        tol is in $k: the review rounds to $10k in headline figures.
        """
        bad = []

        def near(a, b, what, t=tol):
            if abs(a - b) > t:
                bad.append(f"{what}: computed {a:.1f}k, stated {b:.1f}k")

        for s, name in enumerate(SCEN):
            near(self.total_before("inhouse", s), self.stated["before"][0][s], f"in-house before buffer {name}")
            near(self.total_before("external", s), self.stated["before"][1][s], f"external before buffer {name}")
            near(self.total_buffered("inhouse", s), self.stated["buffered"][0][s], f"in-house buffered {name}")
            near(self.total_buffered("external", s), self.stated["buffered"][1][s], f"external buffered {name}")
            near(self.owners * self.months / 12 * self.assumed[s], self.owner_row.inhouse[s], f"owner row from assumed rate {name}", 1.0)
            near(self.owner_hours * self.owner_rate[s] / 1000, self.assumed[s], f"assumed rate from 2,160 h x rate {name}", 0.25)
        near(self.mid("inhouse"), self.stated["mid"][0], "MID in-house", 10)
        near(self.mid("external"), self.stated["mid"][1], "MID external", 10)
        # the v3.12 figures are the same model with 36 owner-months
        was = self.was.get("owners_row_v312")
        if was:
            for s, name in enumerate(SCEN):
                near(self.owners * 36 / 12 * self.assumed[s], was[s], f"v3.12 owner row {name}", 1.0)
        return bad

    def f1_stated(self):
        """The F1 sentence's gaps in $k, as written: (line, (low_gap, high_gap))."""
        ln, m = self.src.grab(r"in-house beats external by \$(\d+)k \(LOW\) and \$(\d+)k \(HIGH\) buffered")
        return ln, (float(m.group(1)), float(m.group(2)))

    def f1_break_even_stated(self):
        ln, m = self.src.grab(r"about \*\*\$([\d.]+)k a person-year\*\* in LOW .*?about \$([\d.]+)k.*?about \*\*\$(\d+)k\*\* in HIGH")
        return ln, (float(m.group(1)), float(m.group(3)))


def cash_by_year(src: Source) -> dict:
    """The yearly cash table: {label: (inhouse_range, external_range)} (columns: External, In-house)."""
    t = src.table(BUDGET, 2)
    out = {}
    for r in t.rows:
        ex, ih = money_range(r.cells[1]), money_range(r.cells[2])
        out[r.cells[0]] = (ih, ex, r.line)
    return out


def check_cash(src: Source, tol: float = 5.0) -> list:
    cash = cash_by_year(src)
    bad = []
    total = cash.pop("Total")
    for i, path in enumerate(("in-house", "external")):
        for s in (0, 1):
            tot = sum(v[i][s] for v in cash.values())
            if abs(tot - total[i][s]) > tol:
                bad.append(f"cash {path} {SCEN[s]}: years sum to {tot:.0f}k, stated {total[i][s]:.0f}k")
    return bad


def check_build_lines(src: Source, tol: float = 5.0) -> list:
    t = src.table(BUDGET, 0)
    rows = {r.cells[0]: r for r in t.rows}
    bad = []
    v4 = [r for k, r in rows.items() if k in ("Shared development, R1 to R4", "Pilot implementation", "Acceptance", "R1 rollout to 11 rigs")]
    stated = money_range(rows["v4 total"].cells[2])
    hours = int(number(rows["v4 total"].cells[1]))
    for s in (0, 1):
        tot = sum(money_range(r.cells[2])[s] for r in v4)
        if abs(tot - stated[s]) > tol:
            bad.append(f"v4 total {SCEN[s]}: lines sum to {tot:.0f}k, stated {stated[s]:.0f}k")
    h = sum(number(r.cells[1]) for r in v4)
    if int(h) != hours:
        bad.append(f"v4 hours: lines sum to {h:.0f}, stated {hours}")
    parts = [r for k, r in rows.items() if k not in ("v4 total", "Build lines total") and not any(r is x for x in v4)]
    top = money_range(rows["Build lines total"].cells[2])
    for s in (0, 1):
        tot = stated[s] + sum(money_range(r.cells[2])[s] for r in parts)
        if abs(tot - top[s]) > tol:
            bad.append(f"build lines total {SCEN[s]}: lines sum to {tot:.0f}k, stated {top[s]:.0f}k")
    return bad
