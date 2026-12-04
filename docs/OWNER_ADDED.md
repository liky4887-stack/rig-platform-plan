# Owner-added scope (v21)

Source: owner voice 5:50 PM Dec 4 2026 (relayed by main) and the research list `rig-ideas-d91784bf.md` (not in the repo). This is NOT derived from the review. Labels come from that list: FACT, INF, HYP.

**Licence steering (owner voice 5:55 PM Dec 4 2026):** Frappe, ERPNext, Metabase, Insights and GPL or AGPL software are NOT to be avoided. The project is internal use only and is never sold ("selling" was a figure of speech). So AGPL/GPL avoidance and the "ask IADC before selling" worry no longer block anything. Licence facts stay labeled as read or open: the IADC page does not state terms for software (OPEN), the HRMS licence pages disagree (OPEN), and the licences of third-party repos in the research list were not read (OPEN). No code was copied from any listed repo. Internal use only is the condition behind every choice here; if that ever changes, the licence review comes first.

| Item | Built | Where | Status |
|---|---|---|---|
| 1 NPT and utilisation | Code Class DocType (owner maps each operation code to Productive, Standby, Down or Other), `logic/npt.py`, KPI page | `api.npt_summary` | Formula from one vendor's public definition (research list). Unmapped hours are shown, never guessed. No IADC code table embedded. IADC licence for software: OPEN |
| 2 Locked reports and audit trail | Frappe submit lock (already), Version log (track_changes), `reopen_reason` required before a signed report can be cancelled (only System Manager can cancel) | `daily_report.py before_cancel` | Different-person approval is not added: the review says the company man signs (L59) |
| 3 Billing from hours | Billing summary (v19) plus `api.create_invoice_draft(customer, item_code, company)`: a DRAFT ERPNext Sales Invoice, one line per rig and rate tier that has a rate, rows without a rate skipped and listed, never submitted. Needs create permission on Sales Invoice | `logic/invoice.py` | The line builder is unit-tested. The real-site test skips on a site with no Company, Customer and sales Item, so the ERPNext insert is UNMEASURED until such a site exists. OPEN: customer, item, company, rates, invoice formula (the review puts invoicing in R1b) |
| 5 Spares | Spare Part DocType with reorder level, stock value only if a unit cost is entered, alert in the roll-up | `logic/ops.py` | Own table plus an optional ERPNext Item link: when set, on hand is read from ERPNext Bin quantities (read-only). The Bin read is UNMEASURED until a stock entry exists on a site |
| 4 Maintenance by hours | Maintenance Rule DocType, running hours since last service from signed-report daywork hours (a proxy), status ok / soon (90 percent) / due | `logic/ops.py` | Equipment run-hours are not recorded (OPEN). No auto work orders |
| 6 Crew certificates | Crew Certificate DocType with expiry status and 30-day warning, alert in the roll-up | `logic/ops.py` | Thresholds are mine (INFERENCE). No "can this person work on this rig" check |
| 9 KPI | KPI page: utilisation and NPT per rig and fleet | | HSE, metres per hour, cost per metre not built (no data source) |
| 10 Decision alerts | Done in v20: overdue decisions and actions in the daily roll-up | | Tracker status is as written in the review |
| 11 Schedule | Done in v16 (Gantt from the review) | | |

Not built, with reason: 7 offline PWA strengthening (queue and form exist; photos, autosave, last-synced banner are OPEN), 8 HSE (no review basis, large), 12 exports (IADC licence question), 13 WITSML (no data source), 14 predictive (needs history), 15 document portal (large).

## Reconsidered after the licence steering
| Item | Decision |
|---|---|
| IADC code table | Imported now: the 34 main code numbers and titles only (no definitions), file `data/iadc_main_codes.json`, loader `setup/iadc.py`, run at install. Source: https://iadc.org/wp-content/uploads/2019/04/DDR-Codes-2-13-2019.pdf. Internal use. Licence for software: OPEN. Sub-codes and the full code set v2.0 are NOT imported (not read in full). NPT class mapping stays the owner's choice. INFERENCE only, not applied: code 24 (non-productive time), 8 (repair) and 25 (operating status) look like candidates for Standby or Down; the IADC text says NPT definitions are company policy |
| Invoice drafts via ERPNext | Built as a draft-only endpoint (row 3) |
| Spares via Item/Bin | Optional link built (row 5) |
| Asset Maintenance | Not adopted yet: it needs Asset records per machine, which the owner has not given. Own Maintenance Rule stays. Revisit when the asset list exists |
| Dashboards (Insights, Metabase, Superset) | Not built. They are separate services that cannot run inside the GitHub Actions site test, so nothing could be measured. Frappe Dashboard Charts and Number Cards are the in-site option. Proposal: wait for the owner to say which tool he will host, then connect it read-only to the same database |
| Frappe Gantt, Frappe Charts, HRMS training doctypes | Licences not read (OPEN). Not used; the schedule has its own Gantt, and certificates have their own table |
