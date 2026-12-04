"""Invoice draft lines from the billing summary. Owner-added (research item 3). The review puts invoicing in R1b (L58, L125): this only PREPARES a draft.
A row without a rate is skipped and listed, never priced. Nothing here submits an invoice."""


def build_lines(rows):
    lines, skipped = [], []
    for r in rows:
        if r.get("rate") and r.get("hours"):
            lines.append({"description": f"{r['rig']} / {r['rate_tier']}", "qty": r["hours"], "rate": r["rate"]})
        else:
            skipped.append(f"{r['rig']} / {r['rate_tier']}")
    return lines, skipped
