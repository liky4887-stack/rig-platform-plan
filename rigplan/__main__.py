"""rigplan command line. Every number printed comes from the review file (data/source), with its line.

  python -m rigplan check
  python -m rigplan breakeven [--asks 120000 120000]
  python -m rigplan schedule
  python -m rigplan track list | due [--as-of YYYY-MM-DD] | set ID STATUS [--note TEXT]
  python -m rigplan report [--lang ar|en] [--out PATH]
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "apps" / "rig_platform"))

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


REPORT_TEXT = {
    "ar": {
        "title": "الحالة المولّدة ({0})",
        "intro": "مولّدة من ملف المراجعة. المقاس = محسوب من أسطر الملف هنا. مفتوح = لم يُقرَّر في الملف. عناوين البنود تبقى بالإنجليزية كما في المصدر.",
        "cost": "التكلفة (مقاس من جدول المقارنة)", "checks": "الفحوص", "items": "البنود", "findings": "الملاحظات", "gaps": "الثغرات (مفتوح)", "none": "لا شيء",
        "be": "نقطة التعادل {0}: {1} ألف دولار لكل مالك في السنة", "line": "سطر",
    },
    "en": {
        "title": "Generated status ({0})",
        "intro": "Generated from the review file. Labels: MEASURED = computed from file lines here, OPEN = not decided in the file.",
        "cost": "Cost (MEASURED from the like-for-like table)", "checks": "Checks", "items": "Items", "findings": "Findings", "gaps": "Gaps (OPEN)", "none": "none",
        "be": "{0}: break-even ${1}k per owner-year", "line": "L",
    },
}


def render_report(as_of: dt.date, lang: str = "ar") -> str:
    T = REPORT_TEXT[lang]
    src, cost, sched, rev = _models()
    dirmark = "\u200f" if lang == "ar" else ""
    out = [f"# {T['title'].format(as_of)}", "", T["intro"], ""]
    if lang == "ar":
        out = ['<div dir="rtl" lang="ar">', ""] + out
    out += [f"## {T['cost']}", ""]
    for s, name in enumerate(SCEN):
        out.append("- " + T["be"].format(name, f"{cost.break_even_per_owner_year(s):.1f}"))
    out += ["", f"## {T['checks']}", ""]
    probs = cost.check() + sched.check_all() + rev.check()
    out += [f"- {p}" for p in probs] or [f"- {T['none']}"]
    out += ["", f"## {T['items']}", ""]
    for it in rev.all_items():
        out.append(f"- {it.id} {it.kind} {it.due or '-'} {it.title} [{it.status}] ({T['line']}{it.line})")
    out += ["", f"## {T['findings']}", ""]
    for f in rev.findings:
        out.append(f"- {f.id} {f.severity}: {f.title} ({T['line']}{f.line})")
    out += ["", f"## {T['gaps']}", ""]
    out += [f"- {g}" for g in rev.gaps]
    if lang == "ar":
        out += ["", "</div>"]
    return "\n".join(out) + "\n"


AN = {
    "ar": {"t": "التحليلات", "i": "الأرقام من نموذج المراجعة. نطاقات المسح اختيارات (استنتاج). مقاس = محسوب هنا، ولا يُعدّ مقاسًا على الموقع الحقيقي إلا بعد صفحة التشغيل.",
           "a": "حساسية سعر المالك (ألف دولار في السنة لكل مالك)", "s": "تأخر بوابة R3", "sig": "أمان البصمة", "off": "العمل دون اتصال (نموذج المزامنة)", "vol": "حجم البيانات",
           "ask": "الطلب", "end": "نهاية الطرح", "cost": "تكلفة التأخر (ألف دولار، قبل الاحتياطي)", "col": "احتمال تصادم", "gap": "الثغرة المفتوحة"},
    "en": {"t": "Analyses", "i": "Numbers come from the review model. Sweep ranges are choices (INFERENCE). MEASURED here means computed here; not measured on the real site until a run page shows it.",
           "a": "Owner ask sensitivity ($k per owner-year)", "s": "R3 gate slip", "sig": "Fingerprint security", "off": "Offline work (sync model)", "vol": "Data volume",
           "ask": "Ask", "end": "Rollout end", "cost": "Slip cost ($k, before buffer)", "col": "Collision probability", "gap": "Open gap"},
}


def render_analyses(lang: str = "ar") -> str:
    from . import sweeps
    from rig_platform.logic import signature as sg
    T = AN[lang]
    src, cost, sched, rev = _models()
    o = ["# " + T["t"], "", T["i"], "", "## " + T["a"], "", f"| {T['ask']} | LOW | HIGH |", "|---|---|---|"]
    for r in sweeps.ask_sweep(cost):
        o.append(f"| {r['ask_k']} | {r['LOW']} ({r['LOW_gap_k']}) | {r['HIGH']} ({r['HIGH_gap_k']}) |")
    o += ["", f"LOW {sweeps.crossover_ask_k(cost, 0):.1f} / HIGH {sweeps.crossover_ask_k(cost, 1):.1f}", "", "## " + T["s"], "", f"| n | {T['end']} | {T['cost']} |", "|---|---|---|"]
    for r in sweeps.slip_sweep(sched, cost):
        o.append(f"| {r['slip_months']} | {r['rollout_end']} | {r['cost_low_k']} to {r['cost_high_k']} |")
    n = 12 * 37 * 30 * 3
    o += ["", "## " + T["sig"], "", f"n = {n} reports (12 rigs, 37 months of 30 days, 3 tours: INFERENCE)", ""]
    for chars in (6, 10, 12):
        o.append(f"- {chars}: {T['col']} {sg.birthday_collision_probability(n, chars):.3e}")
    o += ["", "## " + T["off"], "", "logic/offline.py, tests/test_analyses.py", "", f"## {T['gap']}", "", "- no tablet app, no offline client (OPEN)", "- tours per day, activities and crew per tour for data volume are not in the review (OPEN)"]
    return "\n".join(o) + "\n"


def cmd_analyses(a) -> int:
    text = render_analyses(a.lang)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
    else:
        sys.stdout.write(text)
    return 0


def cmd_report(a) -> int:
    text = render_report(dt.date.today(), a.lang)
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
    r = sp.add_parser("report"); r.add_argument("--out"); r.add_argument("--lang", choices=["ar", "en"], default="ar"); r.set_defaults(f=cmd_report)
    n = sp.add_parser("analyses"); n.add_argument("--out"); n.add_argument("--lang", choices=["ar", "en"], default="ar"); n.set_defaults(f=cmd_analyses)
    a = p.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    raise SystemExit(main())
