"""Utilisation and NPT from signed daily reports. Owner-added scope (research list item 1), not in the review.
Formula, from one vendor's public definition (https://drilllogs.com/product/rig-performance/, read in the research file): utilisation = productive / logged hours;
NPT = (standby + down) / logged hours. Contracts may define NPT differently, so the class of every operation code is DATA the owner enters (Code Class).
No IADC code table is embedded (licence OPEN). Hours of an unmapped code are shown as unmapped and left out of the percentages: no guessed class."""
CLASSES = ("Productive", "Standby", "Down", "Other")


def _empty():
    return {c: 0.0 for c in CLASSES} | {"unmapped": 0.0}


def _finish(b):
    mapped = sum(b[c] for c in CLASSES)
    total = mapped + b["unmapped"]
    out = {k: round(v, 2) for k, v in b.items()}
    out.update({"mapped_hours": round(mapped, 2), "logged_hours": round(total, 2), "complete": total > 0 and b["unmapped"] == 0,
                "utilisation_pct": round(100 * b["Productive"] / mapped, 1) if mapped else None,
                "npt_pct": round(100 * (b["Standby"] + b["Down"]) / mapped, 1) if mapped else None})
    return out


def summarize(activities, mapping):
    """activities: dicts rig, code, hours. mapping: {code: class}. Returns per rig and fleet."""
    rigs, fleet = {}, _empty()
    for a in activities:
        cls = mapping.get(int(a["code"]))
        key = cls if cls in CLASSES else "unmapped"
        rigs.setdefault(a["rig"], _empty())[key] += float(a["hours"])
        fleet[key] += float(a["hours"])
    return {"rigs": {r: _finish(b) for r, b in sorted(rigs.items())}, "fleet": _finish(fleet)}
