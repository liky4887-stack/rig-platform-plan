"""Sensitivity sweeps over the review's own model. Inputs are the review's numbers; the sweep ranges are choices (INFERENCE)."""
from __future__ import annotations

from .cost import CostModel, SCEN


def ask_sweep(cost: CostModel, asks_k=range(60, 261, 20)) -> list:
    """For each fully loaded annual ask per owner (in $k, same for both owners), the verdict in each scenario."""
    rows = []
    for a in asks_k:
        res = cost.evaluate_asks([a * 1000.0, a * 1000.0])
        rows.append({"ask_k": a, **{r["scenario"]: r["verdict"] for r in res}, **{r["scenario"] + "_gap_k": r["gap_k"] for r in res}})
    return rows


def crossover_ask_k(cost: CostModel, s: int, lo=0.0, hi=1000.0) -> float:
    """Ask per owner-year at which the gap is zero, found by bisection over evaluate_asks. Must equal the closed-form break-even."""
    def gap(a):
        return cost.gap(s, 2 * a * cost.months / 12.0)  # same owner-row formula as evaluate_asks, unrounded
    for _ in range(80):
        mid = (lo + hi) / 2
        if gap(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def slip_sweep(sched, cost: CostModel, max_months: int = 12) -> list:
    """Per slip of the R3 gate: where the R3 rollout ends, and the F13 slip cost range (owners plus PM, before buffer)."""
    lo, hi = cost.slip_cost_per_month()
    rows = []
    for n in range(max_months + 1):
        r = sched.r3_slip(n)
        rows.append({"slip_months": n, "rollout_end": r["rollout_end"], "cost_low_k": round(lo * n, 1), "cost_high_k": round(hi * n, 1)})
    return rows
