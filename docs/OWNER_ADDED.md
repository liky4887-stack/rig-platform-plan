# Owner-added scope (v21)

Source: owner voice 5:50 PM Dec 4 2026 (relayed by main) and the research list `rig-ideas-d91784bf.md` (not in the repo). This is NOT derived from the review. Labels come from that list: FACT, INF, HYP. Licences: free and open only, no AGPL dependency added. No code was copied from any listed repo.

| Item | Built | Where | Status |
|---|---|---|---|
| 1 NPT and utilisation | Code Class DocType (owner maps each operation code to Productive, Standby, Down or Other), `logic/npt.py`, KPI page | `api.npt_summary` | Formula from one vendor's public definition (research list). Unmapped hours are shown, never guessed. No IADC code table embedded. IADC licence for software: OPEN |
| 2 Locked reports and audit trail | Frappe submit lock (already), Version log (track_changes), `reopen_reason` required before a signed report can be cancelled (only System Manager can cancel) | `daily_report.py before_cancel` | Different-person approval is not added: the review says the company man signs (L59) |
| 3 Billing from hours | Billing summary (v19). Auto invoice drafts NOT built: needs customer, items and accounts in ERPNext, and the review puts invoicing in R1b | | OPEN: rates, invoice formula |
| 5 Spares | Spare Part DocType with reorder level, stock value only if a unit cost is entered, alert in the roll-up | `logic/ops.py` | Simple own table. ERPNext Item/Bin is the fuller long-term source (OPEN) |
| 4 Maintenance by hours | Maintenance Rule DocType, running hours since last service from signed-report daywork hours (a proxy), status ok / soon (90 percent) / due | `logic/ops.py` | Equipment run-hours are not recorded (OPEN). No auto work orders |
| 6 Crew certificates | Crew Certificate DocType with expiry status and 30-day warning, alert in the roll-up | `logic/ops.py` | Thresholds are mine (INFERENCE). No "can this person work on this rig" check |
| 9 KPI | KPI page: utilisation and NPT per rig and fleet | | HSE, metres per hour, cost per metre not built (no data source) |
| 10 Decision alerts | Done in v20: overdue decisions and actions in the daily roll-up | | Tracker status is as written in the review |
| 11 Schedule | Done in v16 (Gantt from the review) | | |

Not built, with reason: 7 offline PWA strengthening (queue and form exist; photos, autosave, last-synced banner are OPEN), 8 HSE (no review basis, large), 12 exports (IADC licence question), 13 WITSML (no data source), 14 predictive (needs history), 15 document portal (large).
