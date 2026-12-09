# rig-platform-plan: derived build plan

Written Friday, December 4, 2026. Derived only from the review file
`data/source/consolidated-review-plan-v3-12.md` (cited below as `L<line>`).
Plan v3.12 itself, the owner authorization for v3.3 and review rounds 8 to 13 are NOT in our files (L5).

Labels: **MEASURED** = stated in the review at the cited line, or reproduced by a test here.
**INFERENCE** = my reading or arithmetic. **OPEN** = the review does not say; listed, not invented.

## 1. Owner instruction and the plan's own rule

- Owner voice notes, Dec 4 2026, 3:53 to 4:00 PM EET (relayed by the main agent): create the repo, pick the name, take full control,
  build the ERP system as an ERPNext/Frappe-style custom app (never edit core), derive the plan from the review, free tools only,
  separate from The-brain. MEASURED (his words in the WhatsApp record).
- The review's fixed rule L50: "No code before design approval. D11 prototypes are throwaway, kept separate and time-boxed.
  A working prototype is never shipped." Design approval is planned for end of March 2027 (L77, L94). MEASURED.
- The two collide. The owner's later instruction wins for starting work, so the build proceeds. To stay inside the spirit of L50:
  this repo is separate, nothing is deployed or shipped, every artifact is marked `pre-design-approval`, and nothing in it
  counts as an approved design. INFERENCE (my reconciliation). OPEN for the owner: say whether L50 is lifted for good or only for this build.
- No merge to main without the owner's explicit written line and green CI on the run page of the same SHA (standing rules from his earlier
  work, `coding-autonomy` memory). Work goes on feature branches.

## 2. What the review supports building

Modules and releases, L56 to L67 (MEASURED):

| Area | Release | Buildable from the review? |
|---|---|---|
| Rig status and billing: three statuses, rate tiers, billable-hours summaries, revenue-leak tracking | R1 (invoicing R1b) | Partly. Statuses and the idea of tiers are stated. Tier names, rates, billing formula, leak formula are OPEN |
| Daily reports: IADC-style, tablet, offline, signed by the company man | R1 | Signature rule and fingerprint rule only. The IADC field list is OPEN |
| Fleet view: all 12 rigs including the five not operating | R1 | Yes: 12 rigs, 7 operating, 5 not (L42) |
| Maintenance and stock | R1b | Named only. No fields. OPEN |
| HSE, people and payroll, dashboards, rig data link, forecasts | R1b to R4 | Named only. OPEN |
| Copilot: drafts proposals, no self-approval, AI-drafted marking | own track | The rules in L49 and L112 only. Hosting is D4, open |

Fixed rules the code must obey (MEASURED, L48 to L52, L111 to L112):
ERPNext is the single official record; AI proposes and people approve, with no self-approval and the server stamping who asked;
every release passes a gate; permissions come from Frappe roles and user permissions on every path.

## 3. Stages

Each stage ends with tests run locally and the result recorded. "Real run" means a run on a real ERPNext site; this build environment has no
MariaDB, Redis or bench (MEASURED: not found on PATH), so real-site results come only from the CI runs relayed by main. CI green is claimed only from the
Actions run page.

| Stage | Deliverable | Source lines | Verification |
|---|---|---|---|
| S0 | Review-driven toolkit: source reader, cost model (F1), schedule checker (F2, F3, F21), decision register, Dec 7 checklist, findings F1 to F28, gaps | L38 to L416 | 44+ unit tests, recomputed totals against the review |
| S1 | This plan, traceability matrix, gaps list, generated status report | all | tests that every cited number sits on its cited line |
| S2 | `rig_platform/logic`: pure Python domain rules, no Frappe import | L42, L58 to L60, L112, L125, L128, L133, L153 | unit tests |
| S3 | `rig_platform` Frappe custom app, R1 slice: DocType JSON, thin controllers, roles | L58 to L60, L111 | JSON schema checks and logic tests. Since v17 the app is also installed and tested on a real Frappe v16 + ERPNext v16 site in CI; a claim of MEASURED needs the Actions run page of the same SHA |
| S4 | Copilot proposal rules (no self-approval, AI-drafted mark, server-stamped requester) as logic and DocType | L49, L112 | unit tests |
| S5 | Release gate model (R1 gate checklist, wave planner), report generation | L153, L81, L92 | unit tests |
| S6 | Final accounting report to the owner | | docs/ACCOUNTING.md (this pass) |
| S7 | Owner-added modules (docs/OWNER_ADDED.md, docs/ROADMAP.md B, C, D): 19 DocTypes, 18 pages, Arabic-first UI, offline tablet and photos, documents and client role, WITSML preview and curve map, quality, change log | owner messages, not review lines | local tests plus real-site tests and screenshots per CI run |

S2 rules, each from the review:
1. Rig status is one of operating, being prepared, idle (L42). A rig is always in exactly one state.
2. Hours by status and by rate tier are summed per rig and per person (L125). Tier names and rates are OPEN, so tiers are data the owner enters.
3. Signature fingerprint: 12 characters minimum (L134, finding F16). Both 10 and shorter are rejected.
4. Report signed by the company man; the signing build is logged (L132).
5. A proposal cannot be approved by its requester; the requester is set by the server, never by the client (L112).
6. An AI-drafted proposal is marked, and carries its source records (L112).
7. R1 gate checklist: all of R1 used daily on the pilot rig, daily reports in the system for the last four weeks in a row, billing parallel run within the D10 threshold, seven days offline with no loss, performance targets met, fleet reports show all 12 rigs (L153). Thresholds are D10, OPEN.
8. Waves: 3, 4, 4 plus the pilot rig equals 12 (L81, L92); wave 2 is the four remaining operating rigs (L92).

## 4. Gaps that stay open (no invented values)

From the review's own list (L418 and after), plus gaps this build adds:

- Review gaps (MEASURED): hiring shortlist, whether the GM and owner are the same person, authorization signed?, legal counsel, Libyan payroll rules, R4 share of hours, fuel data source, full prototype list P1 to P7, IEC 62443 target level, copilot hosting cost, the "Beating DIOS" blueprint.
- Added by this build: the IADC daily report field list; rate tier names and values; the billing and revenue-leak formulas; status transition rules and who may change status; the role list; offline sync and conflict policy (D8, D12 open); D10 acceptance thresholds; the list of rigs (names, ids, which five are idle); whether R1 invoices at all (no: invoicing is R1b, L58).
- Anything needing the plan text itself (v3.12), which we do not have.

## 5. Decisions for the owner raised by this plan

1. Is L50 lifted for good, or only for this build? (section 1)
2. Provide the plan v3.12 text, so the OPEN items above can be closed from it.
3. Provide: rig list with names and statuses, rate tier names and day rates, the IADC report fields he wants, and the role list.
4. D17 is Tuesday, December 8. The toolkit's `breakeven` command reads the shortlist's asks against the $69.4k LOW and $195k HIGH break-even (F1, L297).
