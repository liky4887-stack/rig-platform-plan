"""rigplan command line. Every number printed comes from the review file (data/source), with its line.

  python -m rigplan check
  python -m rigplan breakeven [--asks 120000 120000]
  python -m rigplan schedule
  python -m rigplan track list | due [--as-of YYYY-MM-DD] | set ID STATUS [--note TEXT]
  python -m rigplan report [--out PATH]
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys

from .cost import CostModel, SCEN
from .schedule import Schedule
from .source import Source
from .tracker import Review, current, due_list, load_state, set_status

STATE = ".rigplan-state.json"


def _models():
    src = Source.load()
    return src, CostModel(src), Schedule(src), Review(src)


def cmd_check(a) -> int:
    src, cost, sched, rev = _models()
    problems = [("cost", p) for p in cost.check()] + [("schedule", p) for p in sched.check_all()] + [("review", p) for p in rev.check()]
    for k, p in problems:
        print(f"[{k}] {p}")
    print(f"{len(problems)} finding(s) from the checks")
    return 0


def cmd_breakeven(a) -> int:
    src, cost, sched, rev = _models()
    print(f"person-years: {cost.person_years:.2f}")
    for s, name in enumerate(SCEN):
        print(f"{name}: break-even ${cost.break_even_per_owner_year(s):.1f}k per owner-year")
    if a.asks:
        for r in cost.evaluate_asks([float(x) for x in a.asks]):
            print(r)
    return 0


def cmd_schedule(a) -> int:
    src, cost, sched, rev = _models()
    print("R4:", sched.r4())
    print("pilots:", sched.pilots())
    print("waves:", sched.waves())
    for p in sched.check_all():
        print("check:", p)
    return 0


def cmd_track(a) -> int:
    src, cost, sched, rev = _models()
    state = load_state(STATE)
    if a.what == "set":
        rev.item(a.id)  # KeyError if the id is not in the review
        set_status(STATE, a.id, a.status, a.note or "")
        print("recorded", a.id, a.status)
        return 0
    if a.what == "due":
        as_of = dt.date.fromisoformat(a.as_of) if a.as_of else dt.date.today()
        for days, it in due_list(rev.all_items(), state, as_of):
            print(f"{it.id:4} {days:+4d}d {it.due} {it.title} [{it.status}] (L{it.line})")
        return 0
    for it in rev.all_items():
        it = current(it, state)
        print(f"{it.id:4} {it.kind:8} {it.due or '-'} {it.title} [{it.status}] (L{it.line})")
    return 0


def render_report(as_of: dt.date) -> str:
    src, cost, sched, rev = _models()
    out = [f"# Generated status ({as_of})", "", "Generated from the review file. Labels: MEASURED = computed from file lines here, OPEN = not decided in the file.", ""]
    out += ["## Cost (MEASURED from the like-for-like table)", ""]
    for s, name in enumerate(SCEN):
        out.append(f"- {name}: break-even ${cost.break_even_per_owner_year(s):.1f}k per owner-year")
    out += ["", "## Checks", ""]
    probs = cost.check() + sched.check_all() + rev.check()
    out += [f"- {p}" for p in probs] or ["- none"]
    out += ["", "## Items", ""]
    for it in rev.all_items():
        out.append(f"- {it.id} {it.kind} {it.due or '-'} {it.title} [{it.status}] (L{it.line})")
    out += ["", "## Findings", ""]
    for f in rev.findings:
        out.append(f"- {f.id} {f.severity}: {f.title} (L{f.line})")
    out += ["", "## Gaps (OPEN)", ""]
    out += [f"- {g}" for g in rev.gaps]
    return "\n".join(out) + "\n"


def cmd_report(a) -> int:
    text = render_report(dt.date.today())
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
    else:
        sys.stdout.write(text)
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="rigplan")
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("check").set_defaults(f=cmd_check)
    b = sp.add_parser("breakeven"); b.add_argument("--asks", nargs="*"); b.set_defaults(f=cmd_breakeven)
    sp.add_parser("schedule").set_defaults(f=cmd_schedule)
    t = sp.add_parser("track"); t.add_argument("what", choices=["list", "due", "set"]); t.add_argument("id", nargs="?")
    t.add_argument("status", nargs="?"); t.add_argument("--note"); t.add_argument("--as-of"); t.set_defaults(f=cmd_track)
    r = sp.add_parser("report"); r.add_argument("--out"); r.set_defaults(f=cmd_report)
    a = p.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    raise SystemExit(main())
