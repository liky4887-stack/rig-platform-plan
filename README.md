# Rig Platform

Rig Platform is the private, Arabic-first drilling operations app built on Frappe and ERPNext v16. The native frontend, backend, setup instructions, tests and planning documents live in this repository. It is separate from the Supabase-backed rigs dashboard.

## Start here

- [Native Frappe application](apps/rig_platform/): DocTypes, business rules, native operations screens and API.
- [Animated interface and private preview setup](docs/ANIMATED_RIG_PREVIEW.md): the new interface uses the same ERPNext database and Frappe login as the operations page. It is opt-in on a private instance. The first preview uses an empty ERPNext database, with no sample or company records. This repository is not a running preview and does not contain the private footage.
- [Project plan](docs/PLAN.md) and [review source](data/source/consolidated-review-plan-v3-12.md): the source is a review of plan v3.12 with the corrected v3.13 view; the full plan v3.12 is not in this repo.

Every number or rule cites a line of the review as `L<n>`. Labels: MEASURED (computed here and shown by a run), INFERENCE, OPEN (not decided in the file).

## Layout
- `rigplan/`: Python tools (cost break-even, schedule checker, decision/finding tracker, report, traceability generator). Stdlib only.
- `apps/rig_platform/`: Frappe custom app for ERPNext v16 (custom app only, core never edited). Pure rules in `rig_platform/logic/`, DocTypes in `rig_platform/rig_platform/doctype/`.
- `tests/`: unittest suite for tools and rules, plus static DocType JSON checks.
- `docs/PLAN.md`: derived plan, stages, open decisions. `docs/SOURCES.md`: sources and licences. `docs/TRACEABILITY.md`: rule to line table.
- `.github/`: CI. Job `toolkit` runs the unittest suite. Job `real-site` builds Frappe v16 + ERPNext v16 + this app on MariaDB and runs the app's tests (doctype/rig/test_rig.py). A result counts only when the Actions run page of the same SHA shows it.

## Use
    python3 -m unittest discover -s tests -t .
    python3 -m rigplan check
    python3 -m rigplan breakeven --asks 120000 120000
    python3 -m rigplan schedule
    python3 -m rigplan track due --as-of 2026-12-07
    python3 -m rigplan report --lang ar --out status.md   # Arabic is the default, --lang en for English

## Rules
Nothing merges to main without the owner's written approval. Feature branches only. Open items are listed in `docs/PLAN.md` section 5; placeholders (`app_email`, `app_license`, roles, rates, rig list) are marked OPEN in the code.

## Current state (v32)
- `docs/ACCOUNTING.md`: every item with status BUILT / UNMEASURED / MEASURED / OPEN. Read this first.
- `docs/ROADMAP.md`: everything added to the plan, none deleted. `docs/OWNER_ADDED.md`: owner scope. `docs/BI_DEPLOY.md`, `docs/BACKUP_DRILL.md`: procedures, NOT measured.
- UI: Arabic first (RTL), English switch. Automation never signs a report and never approves a proposal or decision.
- Real-site proof: the CI job `real-site` and its artifact `real-site-screenshots`. Local tests do not prove it.
