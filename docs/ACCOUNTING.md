# Accounting: what exists and how far it is proven (as of v41)

Labels: MEASURED = an Actions run page for the same SHA showed it (relayed by main). LOCAL = unit tests here only. UNMEASURED = built, no real-site run yet. OPEN = needs the owner. INFERENCE = my reasoning.

## Proof levels (updated v41)
- MEASURED by Actions runs relayed by main: v34 green (70 tests, 2 skips), v35 green, v40 green (70 tests, 0 skips; the draft Sales Invoice test now runs on a real site with throwaway Company, Customer, Item and Price List made in the test only). So v28 to v40 items that have real-site tests are MEASURED, except where listed UNMEASURED below.
- Still UNMEASURED: tablet photo rejection message (v41), cosmetic CSS (KPI card width, Gantt label column, need the screenshots), the restore half of the backup drill (v41 CI step prints drill.txt; MEASURED only if its counts match).
- The older lines below are kept as written for v32 and show the state at that time.

## Proof levels (as of v32)
- MEASURED: everything in v27 (merged to main at 354ce84; v17 run 47365986556 was the first green). This covers the 12-rig setup flow, overview, fleet, reports, proposals, schedule, decisions, billing, automation, KPI, operations, health, import, documents, client portal landing, Arabic and English screenshots.
- v28 real site: RED once (Administrator resolved as company man), fixed in v32 with a test. Everything else in v28 passed per main (screenshots OK). v32 is in CI, no result yet.
- UNMEASURED until a run says otherwise: v29 offline photos, v30 (quality, change log, photos on list and print, backup test), v31 (asset link, WITSML curve map), v32 fix.
- Plan v3.12 itself is not in our files (OPEN). The review file is a review, not the plan.

## DocTypes (19)
Automation Report, Code Class, Controlled Document, Copilot Proposal, Crew Certificate, Crew Member, Daily Report (+ Activity, Crew child tables), HSE Incident, IADC Code, Maintenance Rule, Rate Tier, Repair Log, Rig, Rig Hours Entry, Rig Status Change, Spare Part, WITSML Curve Map. Roles: three internal roles plus Rig Client (no desk access, read-only, client-visible documents only). The real role list is OPEN.

## Pages (18, index 0 to 17)
flow, overview, fleet, reports, proposals, schedule, decisions, tablet, billing, automation, kpi, operations, health, import, documents, work, audit, rigs.

## Items
| Item | Status | Open |
|---|---|---|
| Setup flow, overview, fleet, reports, proposals, schedule, decisions | MEASURED (v27) | Rig list, rates, tiers (OPEN) |
| Signing, locked reports, reopen reason, audit trail | MEASURED (v27) | Offline signing (L59) owner-pending, not built |
| NPT and IADC codes | MEASURED (v27) | Code Class mapping, sub-codes (OPEN) |
| Billing, invoice drafts (never submitted) | MEASURED (v27) | Customer, item, company (OPEN) |
| Maintenance, spares, certificates, HSE, repairs, KPI | MEASURED (v27) | Run-hours source, D10 thresholds (OPEN) |
| Documents and client portal | MEASURED (v27, landing fix) | Real client list (OPEN) |
| Import wizard, WITSML preview, health page | MEASURED (v27) | |
| My work page, Excel export, opt-in pack email | v28 passed except the admin role bug; fix in v32 UNMEASURED | Email account for the pack (OPEN) |
| Offline photos | server side MEASURED (v34: attach, cap of 5, bad_image refused); browser side (IndexedDB queue on a device) UNMEASURED | Likely failures: request.files, File insert for int names, IndexedDB in headless Chrome |
| Data quality, change log, photos on list and print | UNMEASURED (v30) | Print format Jinja is the likeliest failure; read access is not logged |
| Backup drill | Backup half test MEASURED (v34 green); restore half: CI step in v41 writes drill.txt, MEASURED only if live and restored counts match | Real restore on the owner's server |
| Asset link on Maintenance Rule | UNMEASURED (v31) | Hours still from signed reports |
| WITSML curve map | UNMEASURED (v31); demo mapping and sample are SYNTHETIC | Real curve names need an owner sample |
| BI tools hosting | NOT MEASURED, docs/BI_DEPLOY.md only | Which tool (OPEN) |
| IADC DDR XML XSD check | NOT built | The XSD is behind a download form; owner or main must fetch it |
| Rigs tree dashboard (owner's sketch 2026-12-03) | UNMEASURED (v43; v44 adds CI proof of every panel) | Rig type option list is a default set (OPEN); read-only page, desk edits |
| Naqla restyle (all 18 pages, CSS only, Readex Pro self-hosted) | UNMEASURED (v45) | Accent choice (Khatm sky blue) is the builder's pick, swappable; CI now fails if Readex Pro does not load |

## Known cosmetic items
Sixth KPI card wraps; long Gantt labels clip; plan text stays in English (from the review, flagged).

## Hardening done in this pass
- Admin role resolution decided before role checks (v32).
- Client-only users refused by every internal API (permanent guard test, v28).
- Automation boundary: no code path signs a report or approves a proposal or decision.

## Corrections to earlier reports
- The v15 test count was 133, not 134.
- The branch README was replaced by the package README.
