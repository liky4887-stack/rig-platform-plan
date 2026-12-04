# Consolidated review: 12-rig platform plan v3.12, with the corrected v3.13 view

Bottom line: v3.12 is ready for the D17 decision on Tuesday, December 8, but only if the hiring evidence is on the owner's desk by Monday, December 7. The arithmetic holds. I re-added every row, total, percentage and date and found no sum that is wrong. What I did find is one decision-critical sensitivity the plan doesn't show, two schedule claims that no longer hold since the R1/R1b split, and about twenty smaller corrections. None of them changes which way D17 points. One of them, the owner-cost break-even, tells the owner what the hiring shortlist has to show.

Reviewed Friday, December 4, 2026, against the full text of plan v3.12, the owner authorization for v3.3, and review rounds eight to thirteen. Every figure comes from the plan's own lines unless I say otherwise. External facts in the plan (software release dates, prices, legal articles) weren't re-checked at source in this pass. Earlier rounds checked them. Where the sources say nothing, I flag a gap and don't fill it in.

How to read this: section 2 is the plan as it stands, corrected. Each correction is tagged **[v3.13]** and points to a finding in section 4. Section 3 shows what earlier rounds closed. Section 5 lists what still needs the owner, and who does what before Dec 8.

## 1. Executive bottom line

### Is the plan ready for Dec 8?

Yes, as a document. The design-phase framework, the gates, the like-for-like cost comparison, the tripwire and the reserve are all internally consistent. What D17 now turns on is a fact the document can't supply: can you hire two senior Frappe owners, at what cost, and can they start in February 2027?

### What must be true before Tuesday, Dec 8

1. **The hiring evidence is in front of the owner** by Monday, Dec 7: a market check or shortlist for the two senior Frappe owner roles, with salary asks and earliest start dates. Nothing in the files shows that this exists yet. If it doesn't exist by Dec 8, the plan's own rule applies: that is itself evidence against in-house.
2. **The shortlist is read against the break-even** (finding F1). The in-house path stays cheaper in every matched scenario only while the real, fully loaded cost per owner stays at or below about **$69k a person-year** in the LOW case (the plan assumes $47.5k) and about **$195k** in the HIGH case (the plan assumes $119k). Above about $69k, in-house is a choice for control, not for price. That is still a legitimate choice, but it should be named as one.
3. **The owner gives his one-line yes on open items 7 and 8**: the freeze wording and the TEE acceptance rule.
4. **It is settled who signs D17.** The register names the general manager as the decision owner, and the plan requires the owner's written yes. If those are two people, both sign (F12).
5. **D17 is signed on the v3.13 figures**, which differ from v3.12 by one month of owner salary (F14). In-house is $1.32M to $3.67M buffered with the reserve, against $1.47M to $4.21M external.

### Recommended D17 wording, depending on what the shortlist shows

This is my recommendation, not something the plan contains.

- **The shortlist shows credible candidates for both roles, able to start by February 2027 (or within the slip window), with asks inside the break-even:** sign in-house with the written productivity assumption, both checkpoints, the 30% tripwire and the $100k to $350k reserve, exactly as rows 13 and 14 describe.
- **Candidates exist but cost more than about $69k a person-year:** sign in-house only if the owner wants control and accepts that the price edge is gone in the LOW case. Otherwise sign external.
- **No shortlist:** sign external, or sign in-house on the condition that both owners are contracted by a named date (I suggest Sunday, January 31, 2027, alongside D3), after which D17 reverts to external. Either way, ask now for the pre-qualified vendor quote (row 10). Asking for a quote commits no money, and the delegate already has authority to request it.

### Findings at a glance

- **No critical errors.** No sum, total or date is wrong in a way that changes D17.
- **High (2):** F1, the owner-cost break-even isn't shown, and D17 rests on it. F2, the R4 forecast dates assume maintenance data that only arrives with R1b.
- **Medium (12):** F3 to F13, plus F13b. These cover pilots, the v17 upgrade, R4 costing, the D5 server, D15, the post-2030 view, staffing on the in-house path, the D11 signature wording, the open-items list, governance signatures, slip cost and replica routing.
- **Low (15):** F14 to F28. Smaller money corrections, the fingerprint length, hardware counts, the payroll cycle count, wave composition, wording, weekend deadlines and cosmetics.

## 2. The plan as it stands (v3.12, corrected to v3.13)

### 2.1 What the platform is, and the rules it never breaks

One platform for a 12-rig drilling contractor in Libya. It covers rig status and day-rate billing, daily reports, maintenance and stock, HSE, contracts, crews and payroll, and dashboards. Every rig is always in one of three states: operating, being prepared or idle. Of the twelve rigs, seven are operating and five are not.

The official record is ERPNext v16 (Frappe Framework). A separate decision layer reads it, and Superset provides reporting. An AI copilot comes later, on its own build track, and only ever drafts proposals.

The fixed rules:

- **Truth lives in one place.** ERPNext is the single official record. Nothing else writes official numbers.
- **AI proposes, people approve.** The copilot has no account of its own. It works only through the requesting user's token, with read rights and a narrow scope to write proposals, and the server stamps who asked. No one can approve their own proposal.
- **No code before design approval.** D11 prototypes are throwaway, kept separate and time-boxed. A working prototype is never shipped.
- **Every release has a gate.** A release reaches the fleet only after its pilot meets measured acceptance thresholds and the owner signs.
- **Owned.** Every design and setting lives in the owner's repository, which was set up in Stage 0.

### 2.2 Scope and modules

| Area | What it covers | Release |
|---|---|---|
| Rig status and billing | Three statuses, rate tiers, billable-hours summaries, revenue-leak tracking | R1 (invoicing in R1b) |
| Daily reports | IADC-style daily report on the tablet, offline, signed by the company man | R1 |
| Fleet view | All 12 rigs, including the five not operating | R1 |
| Maintenance and stock | Work orders, meter-based and calendar PMs, spares, stock moves, certificates, BOP tests (API RP 7L/8B, ISO 14224 coding) | R1b |
| HSE | Basic HSE in R1b. Full suite, including inspections (API RP 4G listed), in R2 | R1b / R2 |
| People and payroll | Frappe HR, employee master, then Libyan payroll with parallel runs | R2 (payroll live January 2030) |
| Dashboards and SSO | Superset through Frappe OAuth from R1, extended in R2 | R1 to R2 |
| Rig data link | Read-only drilling data over WITS0/WITSML through a one-way data diode | R3 |
| Copilot | Drafts proposals only. Launch around months 26 to 27 | Own track after the R1b gate |
| Forecasts | Spare parts, fuel, failure risk, once 24 months of clean history exist | R4 |

**Interim rule (owner-approved Nov 27):** until R1b is live on a rig (about early 2029), crews keep their current systems for work orders, stock, certificates and BOP test records. R1 asks for none of those records, so nothing gets entered twice. **[v3.13, F23]** The rule should also name the other records R1 doesn't hold (HSE incidents and permits, API RP 4G inspection records), and section 3 should say which release owns RP 4G inspections.

### 2.3 Release phasing and schedule

Kickoff is February 2027, which is month 1. Stage 0 (December 2026 to January 2027) is under way: the owner's repository, a Stage 1 test server with dummy data, the start of the revenue baseline, legal and other quotes, and decisions D17 and D9.

| Months | Dates | Work |
|---|---|---|
| 1-2 | Feb-Mar 2027 | Design and D11 prototypes (P1 to P7). Design approval and scope freeze. Checkpoint 1 (soft read) |
| 3-8 | Apr-Sep 2027 | R1 build. The production-quality slice comes first. Checkpoint 2 on Aug 31, 2027 (R1 build month 5) |
| 9-11 | Oct-Dec 2027 | R1 pilot on one rig, at least three months, with a full billing parallel run |
| 12 | Jan 2028 | R1 gate |
| 13-18 | Feb-Jul 2028 | R1 waves: 3 + 4 + 4 = 11 rigs. R1b built in parallel by a separate build squad |
| 19-21 | Aug-Oct 2028 | R1b pilot (three months) |
| 22 | Nov 2028 | R1b gate. The copilot track starts. D14 is due |
| 23-27 | Dec 2028-Apr 2029 | R1b to the fleet. R2 built and piloted. Copilot launch around months 26-27 (Mar-Apr 2029) |
| 28-30 | May-Jul 2029 | R2 gate and R2 to the fleet. R3 built (after the IEC 62443 review) and piloted on one rig |
| 31 | Aug 2029 | R3 gate |
| 31-32 | Aug-Sep 2029 | ERPNext v17 upgrade window, between the R3 gate and the R3 rollout. **[v3.13, F4]** Ends with a regression gate |
| 33-37 | Oct 2029-Feb 2030 | R3 to the fleet. Payroll parallel runs in Nov-Dec 2029. Payroll live January 2030 |

I checked every month number against its calendar month for all 37 months, and they all match.

**Waves.** Wave 1 has two operating rigs and one non-operating rig, which tests the idle-rig path early. **[v3.13, F21]** The counts don't allow wave 2 to be a "mix". After the pilot rig and wave 1, four operating and four non-operating rigs remain. If wave 3 is "the rest, idle" (four rigs), then wave 2 is the four remaining operating rigs. Correct the wording, and re-sort by status at each go/no-go, because statuses will change by 2028.

**Slip rule.** Design may run to Wednesday, June 30, 2027 at the latest, and everything downstream moves with it, checkpoint 2 included. **[v3.13, F13]** What a month of slip costs, and where payroll lands if R2 slips, aren't stated.

**R2 and R3 pilots. [v3.13, F3]** Section 6 says R2 and R3 "follow the same pattern" as R1b's three-month pilot. The schedule can't support that. R2 is built and piloted inside five months (months 23 to 27). R3 is built and piloted inside three (months 28 to 30). Either the owner accepts shorter pilots in writing, or R3 slips.

**R4. [v3.13, F2]** "Pilot-rig insights from about late 2029, fleet history around August 2030" holds only for data captured in R1. Spare-parts and failure-risk forecasts need R1b data. Corrected dates: around **August 2030** on the pilot rig and around **April 2031** fleet-wide. The source of the fuel data isn't stated.

### 2.4 Architecture: the official record, offline rigs and sync

- **One ERPNext v16 site** holds the official record. Point-in-time recovery limits potential data loss to minutes. Live, decision, test and backup servers. **[v3.13, F17]** The hosting line names four servers. The architecture also needs a read replica, Superset, the MDM server and Langfuse, and in R3 a readings store. Confirm they're included, or price them.
- **Reporting and the copilot read from a read replica** under Frappe's own permission system. **[v3.13, F13b]** Section 2 still reads as though routing is automatic. The eighth-round finding (routing is opt-in per endpoint, with a CI test that fails when a copilot or report endpoint isn't replica-routed, and a check of how replica lag treats a permission that was just revoked) sits only in a log and in P6. Move it into section 2.
- **Offline capture.** Rigs work up to seven days offline with a no-loss queue on rugged ATEX/IECEx tablets. Sync is designed for poor satellite links. The method is D8. The conflict policy is D12, which gates the R1 build.
- **Device management.** D13 (MDM) covers enrollment, key attestation per tablet model, build pinning and remote wipe. If a tablet is lost or wiped, D12/DD-02 set the fallback: a second tablet per rig or a paper copy signed the same day, and a re-entry and re-sign rule.
- **Superset** signs users in through Frappe over OAuth from R1. Server-side sessions are required so that deprovisioning ends a session (P7).
- **Upgrades.** ERPNext v16 is supported to the end of 2029 (planned). v17 goes in at months 31 to 32. Fallback: stay on v16 under partner support past end-of-life, and upgrade in the first window between gates after the R3 gate. In practice that window comes after February 2030, outside the budget window (F8).

### 2.5 Permissions, AI security and dashboards

- **Who sees what** comes from Frappe roles and user permissions, the same rules on every path: screen, API, replica, Superset and copilot.
- **Copilot credentials (DD-11).** The copilot uses only the user's session token and has no standing access. The token lives in the tool layer and never enters the model's context or logs, Langfuse traces included. Every AI-drafted proposal is marked as AI-drafted, and its source records are shown on the approval screen. The server stamps who asked. No one can approve their own proposal. A prompt-injection test runs at the gate of the release that ships each AI feature.
- **Standard:** OWASP ASVS 5.0 for the application, plus pen tests before the pilot and once a year after that.
- **[v3.13, F18]** The copilot's model hosting is "quoted under D4" and sits in no cost row on either path. The programme total leaves it out.

### 2.6 Rig data link: WITS/WITSML, data diode, IEC 62443, data ownership

- **R3 only reads.** A collector on the rig side reads the recorder (WITS0 or WITSML) and sends data out through a hardware data diode, so nothing can flow back into the control network.
- **Diodes:** 7 units at £4k to £20k each, which is $37k to $183k at about 1.31 dollars to the pound. That covers the seven operating rigs first. Non-operating rigs join when reactivated. **[v3.13, F19]** The R3 rollout line prices installation on 12 rigs, but only 7 diodes are bought. Either limit R3's programme scope to 7 rigs, or add a contingent line for 5 more diodes: $26k to $131k at the same prices.
- **IEC 62443 review:** 80 to 160 hours inside the custom-work line, before R3 is built. **[v3.13, F28]** The plan doesn't say which target security level or which zone-and-conduit model the review will assess against. Define both at R3 design.
- **Data ownership (D16):** who owns drilling data, and whether the recorder vendor and each operator allow access. This is settled contract by contract. Deadline: before the R3 build. **[v3.13, F28]** Bring D16 forward to the R1b gate (November 2028), and put a data-rights clause into every contract signed or renewed from now on. Otherwise contracts signed in 2027 and 2028 decide the answer by default.

### 2.7 Billing and the revenue cycle

- **R1** records status and hours by person and by rate tier, and produces billable-hours summaries for whoever issues the invoices. Invoicing moves into the system in R1b.
- **Revenue leak** is measured before anything is built. The baseline uses the last 12 months of invoices already held, and finance and contracts own it (about 200 to 400 hours across the 7 operating rigs). It finishes once the D3 records are in. If D3 slips, the baseline ends in April. **[v3.13, F18]** Those internal hours are in no row. That's fine, but say so.
- **Pilot billing:** a full parallel run against the current process during the R1 pilot. Gate threshold under D10.
- **Dispute evidence:** the company man's signature on the daily report (section 2.8). Hours by tier are cross-checked against his own morning report.

### 2.8 Client signature and Law 6/2022

- **Signing (DD-02):** a key pair per signer, generated in the tablet's secure hardware and unlocked by PIN, signing a canonical report format. Key attestation is verified at enrollment for each tablet model. The app build that signed each report is logged.
- **Counterparty record:** at signing, the screen shows a short fingerprint of the signed report, and the company man adds it to the morning report he sends over his own link. That gives an independent record on the same day. The full copy goes to the operator on sync and is checked against the fingerprint.
- **[v3.13, F16]** Fix the fingerprint at **12 characters minimum** (60 bits), or use a QR code of the full hash. At 10 characters (50 bits) the plan's own brute-force argument applies. A published hashcat benchmark gives about 21 GH/s for SHA-256 on one RTX 4090, so a matching variant takes about 15 hours on a single consumer GPU. At 60 bits it takes about 1.7 years on one card, or about 11 weeks on eight. The hours-by-tier cross-check limits what an attacker gains, but there's no reason to leave the gap.
- **TEE rule (open item 8):** whether keys held in a TEE are accepted if the chosen ATEX tablet has no StrongBox. This feeds D8 and D13.
- **Law 6/2022:** a Libyan lawyer advises on whether the e-signature is valid and whether a licensed certification provider is needed, on Article 78 (personal data, which bears on D5 hosting), and on contract clauses or side letters. **[v3.13, F24]** The legal line ($5k to $15k) was set before the D16 contract-by-contract review was added. Get a quote against the full scope.

### 2.9 Maintenance, stock, HSE and standards

- **R1b:** work orders, PM by meter and by calendar, spares and stock, certificates and BOP tests. Failure coding follows ISO 14224. Equipment practice follows API RP 7L and 8B. ISO 55000:2024 sets the asset-management frame.
- **R1 shows no maintenance figures, on purpose.**
- **HSE:** basic in R1b, full suite in R2. API RP 4G appears under inspection, but no release is named for it (F23).

### 2.10 ERPNext, accounting books (D15) and Libyan payroll

- **D15** decides whether ERPNext's accounting books go live or stay in the current system. A Libyan accountant advises. **[v3.13, F7]** The deadline reads "during design, before the R1b build". Those are a year apart. Set it at Wednesday, March 31, 2027, with design approval. If the books stay outside ERPNext, an integration or reconciliation is needed, and no cost row prices it. Flag it as unpriced until the accountant's quote is in.
- **Payroll:** Frappe HR from R2. Libyan payroll rules built as custom work (200 to 400 hours, a placeholder until the payroll specialist sizes it). Parallel runs in November and December 2029. Live in January 2030, which the plan says avoids carrying year-to-date balances over. **[v3.13, F20]** "Two to three pay cycles" can't fit into November and December with monthly pay. Say "two monthly cycles", or start in October to get three. **Gap:** the plan doesn't list the Libyan payroll rules themselves. Have the payroll specialist confirm that the tax year is the calendar year, since the January date depends on it.
- Payroll is excluded from the R2 gate and has its own sign-off. Payroll cutover never overlaps a deployment.

### 2.11 Pilots, acceptance and gates

- **Pilot rig (D7) scorecard:** operating 20%, plus six criteria at 15, 15, 15, 15, 10 and 10. The weights add up to 100%. A rig with no link at all is ruled out. The R1b pilot rig is re-scored in mid-2028.
- **R1 gate:** all of R1 used daily on the pilot rig, daily reports done in the system for the last four weeks in a row, the billing parallel run within the D10 threshold, seven days offline with no loss, the performance targets met, and fleet reports showing all 12 rigs.
- **Data migration:** a 98-out-of-100 sample proves the true match rate is above 93.8% at 95% confidence. I recomputed that (Clopper-Pearson, one-sided) and got 93.84%. Thresholds are under D10, due by the end of design.
- **[v3.13, F4]** Add a post-upgrade regression gate in September 2029. Re-run the acceptance suites for R1, R1b, R2 and R3 on v17 in the test environment, and have the owner sign the production deployment before the R3 rollout starts. Otherwise the R3 gate is signed on v16 and the fleet runs R3 on v17 untested.

### 2.12 Governance

- **Owner authority (authorization for v3.3, Nov 27).** The R1/R1b split was approved with two conditions: the scope freeze and the interim processes. D11 was approved with guardrails. The delegate (plan author and build lead) runs design and the prototypes, sets up Stages 0 and 1, corrects the plan and requests quotes. The owner keeps spending, production deployments, gates, contracts and decisions D1 to D16. **[v3.13, F12]** In the file, the delegate's name is a placeholder and there's no signature. D17 and the tripwire roles came after it and aren't in it. Until D1 sets cash limits (due March 31), every spend, Stage 0 included, needs the owner's approval each time.
- **D10 acceptance thresholds** for every gate, proposed and due by the end of design.
- **AI security:** see section 2.5.
- **Tripwire (rows 13 and 14).** Assumption: AI-assisted owner hours stay at or below 30% of the estimated hours. The basis: about 10,500 owner hours, less 25% for operations, servers and vendors, leaves about 7,875 hours. That's 30% of 26,000 or 34% of 23,000. I re-derived it and it holds. The 25% is deliberate headroom. Checkpoint 1 at the end of design is a soft read. Checkpoint 2 on Tuesday, August 31, 2027 weighs the slice at 60%. If it fires, the reserve buys external capacity, or short-term Frappe-partner help to finish R1, and the R1b build (from February 2028) goes to the pre-qualified vendor, which has about five months to onboard during the pilot. The owner pulls it.
- **Scope freeze (open item 7):** the approved text says both "when design ends" and "end of March 2027". The slip rule allows design to run to June 30. The owner's one-line yes to "end of design" settles it.

### 2.13 Staffing and the hiring shortlist

Roles the plan needs:

- **In-house path:** two named senior Frappe technical owners (row 9), the PM/product owner (D9, both paths), a rollout squad (row 4, cash), a 24/7 on-call rota drawn from existing IT (allowance), people on the ground and trainers, and the Frappe partner as backstop.
- **External path:** a vendor team, a part-time technical reviewer on the owner's side (0.3 to 0.5 of a person), the PM, and the rota placeholder.
- **Specialists on both paths:** security firm, industrial-security reviewer, Libyan lawyer, Libyan accountant, payroll specialist, tablet and diode suppliers.

**Shortlist status:** the files hold no shortlist and no market check. **[v3.13, F9]** The plan's two-squad structure (a rollout squad and a build squad) plus a separate copilot track is written for a vendor team. On the in-house path, months 22 to 27 put R1b rollout support, the R2 build, the copilot track and production support on the same two owners plus AI. D9 (Tuesday, December 15) must name who staffs each squad on whichever path D17 picks.

### 2.14 Budget

Rates are senior hourly rates of $22 to $55 (North Africa, low and high). The rates in the external-equivalent column are $45 to $100.

**Build lines ("build lines only", re-added from scratch):**

| Line | Hours | Cost |
|---|---|---|
| Shared development, R1 to R4 | 11,200 | $246k-$616k |
| Pilot implementation | 960 | $21k-$53k |
| Acceptance | 480 | $11k-$26k |
| R1 rollout to 11 rigs | 3,400 | $75k-$187k |
| **v4 total** | **16,040** | **$353k-$882k** |
| PM, about 36 months | about 6,200 | $140k-$340k |
| Training | 1,100 | $25k-$60k |
| v17 upgrade | 400-800 | $9k-$44k |
| Custom work | 1,600-2,600 | $35k-$143k |
| Data diodes (7) | | $37k-$183k |
| Rollouts: R1b, R2 (4,000-6,000 hours) and R3 ($80k-$200k) | | $168k-$531k |
| Copilot track | 800-1,400 | $18k-$77k |
| **Build lines total** | **about 30,100-34,200** | **$785k-$2.26M** ($900k-$2.6M with 15% buffer) |

All of these sums are correct. The external-equivalent v4 total of $722k to $1.6M is also correct.

**Like-for-like comparison (Dec 2026 to Feb 2030, before buffer):**

| Row | In-house | External |
|---|---|---|
| 1 Core build (v4 less R1 rollout, plus custom, upgrade, copilot) | effort, $0 | $340k-$959k |
| 2 PM | $140k-$340k | $140k-$340k |
| 3 Training | $25k-$60k | $25k-$60k |
| 4 Rollout labour (R1, R1b, R2, R3) | $243k-$718k | $243k-$718k |
| 5 Tablets and diodes | $67k-$283k | $67k-$283k |
| 6 Hosting | $21k-$29k | $21k-$29k |
| 7 Pen tests and code review | $35k-$130k | $35k-$130k |
| 8 Legal, accountant and payroll | $15k-$40k | $15k-$40k |
| 9 Owners / technical reviewer | **[v3.13] $293k-$734k** (was $285k-$715k) | $40k-$165k |
| 10 Rota plus partner / 24/7 placeholder | $150k-$390k | $120k-$300k |
| 11 Support | effort, $0 (7,400-8,700 hours) | $165k-$475k |
| 12 People on the ground plus travel | $70k-$160k | $70k-$160k |
| 13 Reserve (tripwire fallback) | $100k-$350k | none |
| **Total before buffer** | **[v3.13] $1.16M-$3.23M** (was $1.15M-$3.22M) | **$1.28M-$3.66M** |
| **With 15% buffer (reserve added after the buffer)** | **[v3.13] $1.32M-$3.67M** (was $1.31M-$3.65M) | **$1.47M-$4.21M** |
| MID | **[v3.13] about $2.49M** (was $2.48M) | about $2.84M |

- **Matched scenarios [v3.13]:** in-house is about 17% to 21% cheaper without the reserve (was 18% to 22%), and about 10% to 13% cheaper with it (was 11% to 13%). MID is about 12% cheaper.
- **Worst case** (external plus a year of owner salaries, if the tripwire fires late): $1.57M to $4.45M. Unchanged and correct.
- **Programme headline:** "$1.3M to $4.2M depending on path". Unchanged.
- **In-house cash, line 16 [v3.13]:** about $650k to $1.77M (was $640k to $1.75M). Owners are priced from February 2027 to February 2030, 37 months.
- **Owner rate:** $47.5k to $119k a person-year is 2,160 paid hours at $22 to $55. **[v3.13, F1]** That's a rate card at the same hourly rate, not salary plus employer costs, so calling it "fully loaded" claims more than the derivation shows. The shortlist's asks replace it.

**Cash by year (before buffer and reserve):**

| Year | External | In-house |
|---|---|---|
| Stage 0 (Dec 2026) | $5k-$20k | $5k-$20k |
| 2027 | $375k-$1.08M | $335k-$940k |
| 2028 | $475k-$1.32M | $360k-$980k |
| 2029 | $395k-$1.16M | $320k-$860k |
| 2030 (Jan-Feb) | $30k-$80k | **[v3.13] $38k-$85k** (was $30k-$70k) |
| **Total** | **$1.28M-$3.66M** | **[v3.13] about $1.06M-$2.89M** |

The external column sums exactly. **[v3.13, F15]** The in-house 2030 row now includes the second month of owner salaries ($8k to $20k) and names the R3 rollout tail, which the v3.12 wording left out.

**Reserve and buffer definitions.** The buffer is 15% on all rows on both paths. The reserve ($100k to $350k, in-house only) is added after the buffer. It funds the tripwire fallback (external capacity, or partner help to finish R1) and the partner backstop. It isn't general contingency.

### 2.15 Risks (as the plan carries them, plus this review)

- **Owner productivity:** the in-house price rests on AI tooling doing about 70% of 23,000 to 26,000 hours of work to gate quality. Tested by the checkpoints and the tripwire.
- **Hiring:** two senior Frappe owners by February 2027, over the holidays. Unproven (section 1).
- **Connectivity (D2):** VSAT and microwave. Starlink had no Libya licence as of September 2026.
- **Hosting law (D5, Article 78):** may force servers inside Libya, for which there's no local quote yet (F6).
- **Key-person risk:** two owners, with the partner backstop and code in the owner's repository.
- **Upgrade risk:** v16 support ends in late 2029, close to R3 and payroll (F4).
- **Signature disputes:** offline window, sign-what-you-see, lost tablets. Mitigated in DD-02.
- **Added by this review:** owner cost above the break-even (F1), wrong R4 expectations (F2), compressed R2/R3 pilots (F3), and post-2030 run cost not shown (F8).

### 2.16 Decision register (v3.13)

| ID | Decision | Owner | Deadline | Status |
|---|---|---|---|---|
| D1 | Approval matrix and spending limits | GM, finance | Wed Mar 31, 2027 | Open |
| D2 | Rig connectivity | IT, rig managers | Fri Jan 15, 2027 (F26) | Open |
| D3 | Historical data | Maintenance, stores, finance | Sun Jan 31, 2027 (F26) | Checklist sent |
| D4 | AI hosting | GM, IT, legal | Jan 2028 (R1 gate) | Deferred on purpose |
| D5 | Where ERPNext runs | GM, IT, legal | Wed Mar 31, 2027. **[v3.13]** Live by Fri Apr 30 (F6) | Open |
| D6 | Status baseline | Operations, contracts | Fri Jan 15, 2027 | Template sent |
| D7 | Pilot rig | Operations manager | Wed Mar 31, 2027 | Open |
| D8 | Offline capture method | Tech lead, operations | Wed Mar 31, 2027 | Open |
| D9 | Delivery team and product owner | GM | Tue Dec 15, 2026 | Open. **[v3.13]** Names squads per path (F9) |
| D10 | Acceptance thresholds | Steering group | Wed Mar 31, 2027 | Proposed |
| D11 | Throwaway prototypes | Owner | Nov 27, 2026 | Approved. **[v3.13]** Signature wording (F10) |
| D12 | Conflict policy | Tech lead, operations | Wed Mar 31, 2027 | Open. Gates the R1 build |
| D13 | Tablet MDM | IT, security | Wed Mar 31, 2027 | Open |
| D14 | Copilot launch timing | GM, IT | Nov 2028 (R1b gate) | Open |
| D15 | Accounting books | Finance, GM | **[v3.13]** Wed Mar 31, 2027 (was "during design, before R1b build") | Open |
| D16 | Drilling data rights | Contracts, legal | **[v3.13]** Nov 2028, plus a clause in new contracts now (was "before R3 build") | Open |
| D17 | In-house or external | GM. **[v3.13]** Plus the owner's written yes (F12) | Tue Dec 8, 2026 (proposed, owner to confirm) | Open |

## 3. Status of earlier review findings

**Closed by v3.12 (checked in the text):**

- **Round 13:** the three stale lines are fixed. Line 16 now reads "Feb 2027 to Jan 2030 (36 months)", the reserve line is fixed, and line 15 reads "$1.3M to $4.2M". The worst case is relabeled. Partner help is in the reserve. The 25% is written down as headroom. The R3 gate has its own row (month 31). v17 sits in months 31 to 32 and the R3 rollout in months 33 to 37.
- **Round 12:** the threshold is 30%, inside its own derivation. The ratio is defined (owner hours against the estimate, with item review included). Firing now acts on R1b, not R1. The yearly owner-months match row 9.
- **Rounds 8 to 11:** the like-for-like table, R1 rollout counted once, matched scenarios, the productivity assumption with its measurement, tripwire and reserve, the support row, the technical reviewer on the external path, yearly cash per path, the corrected headline, the fingerprint at signing, the token kept out of model context, AI-drafted marking, TEE as an open item, freeze tied to the end of design (pending), the Stage 0 cash row, the slip rule, copilot moved to months 26 to 27, server-side Superset sessions, attestation, build pinning and the wipe fallback.

**Still open from earlier rounds:**

- **Open items 7 and 8:** the owner's one-line yes.
- **Item 3:** the hiring shortlist.
- **Replica routing:** the round-eight finding is in P6 and a log but not in section 2 (F13b).
- **Logs:** move them to a separate file. They're still more than half the document. Do this in the next major version.
- **"Beating DIOS" blueprint:** still missing from the files.
- **Owner authorization:** delegate unnamed and unsigned (F12).

## 4. Reviewer findings

### High

**F1. The owner cost is a rate card, and D17 hinges on it.** Where: rows 9 and 16, D17 and section 18.

- **What's wrong:** the in-house price edge depends almost entirely on row 9. With the reserve, in-house beats external by $155k (LOW) and $542k (HIGH) buffered. That equals about $135k and $471k before buffer, spread over 6.17 owner person-years. So in-house keeps its price edge only while the real cost per owner stays at or below about **$69.4k a person-year** in LOW (assumed $47.5k, about $21.9k of headroom) and about **$195k** in HIGH (assumed $119k, about $76k of headroom). Separately, $47.5k to $119k is just 2,160 hours at $22 to $55. Calling it "fully loaded" isn't supported by that derivation.
- **Correction:** add the break-even sentence to D17 and section 18, replace row 9 with the shortlist's asks before signing, and change "fully loaded" to "2,160 paid hours at the rate card; the shortlist replaces it".

**F2. The R4 dates assume data R1 doesn't collect.** Where: section 4 roadmap and schedule row 14 (R4 stages).

- **What's wrong:** the plan anchors R4 at 24 months after the R1 pilot (around late 2029) and after the last R1 wave (around August 2030). But R1 records no maintenance, stock or failure data, by design. Spare-parts and failure-risk forecasts depend on R1b. R1b's pilot starts in August 2028 and its fleet rollout ends in April 2029.
- **Correction:** "R1-based insights (status, lost time, daily-report trends): pilot rig from about late 2029, fleet from about August 2030. Spare-parts and failure-risk forecasts: pilot rig from about August 2030, fleet from about April 2031, earlier only where D3 recovers clean history. Fuel: source to be named in design."

### Medium

**F3. The R2 and R3 pilots can't be three months.** Where: section 6 ("R2 and R3 follow the same pattern") and schedule months 23 to 30.

- **What's wrong:** R2 is built and piloted inside five months, and R3 inside three, while R2 is going to the fleet.
- **Correction (owner's choice):** (a) accept shorter pilots in writing, at least 8 weeks each for R2 and R3. Move the IEC 62443 review, diode procurement and the D16 permissions forward into months 23 to 27, since that isn't squad build work. Or (b) keep three-month pilots and slip the R3 gate to about month 33 to 34, which pushes the R3 rollout to about May 2030, outside the budget window. I recommend (a).

**F4. No regression gate after the v17 upgrade.** Where: schedule months 31 to 32 and section 6.

- **What's wrong:** the R3 gate is signed on v16. Then the upgrade changes production on live rigs, and R3 goes out on v17 without a re-test.
- **Correction:** add "Sep 2029: re-run the R1, R1b, R2 and R3 acceptance suites on v17 in test; the owner signs the production deployment before the R3 rollout."

**F5. R4 is costed inside the programme but built after it.** Where: line 1 ("R1 to R4", 11,200 hours) against the Feb 2030 window. See F8 for the post-2030 view.

- **What's wrong:** R4 can't start before 2030 to 2031. Owners are priced only to February 2030, and the vendor support contract doesn't build R4. R4's share of the 11,200 hours isn't stated.
- **Correction:** state R4's share in the design re-estimate. Show R4 as a post-programme phase with its own budget and owner, and take its hours out of the programme lines once sized.

**F6. The D5 server may not exist when the slice needs it.** Where: D5 (Mar 31, 2027), the slice (R1 month 1, April 2027) and checkpoint 2 (Aug 31).

- **What's wrong:** if D5 picks servers inside Libya ("needs a local quote"), they're unlikely to be live in April. Without the slice, checkpoint 2 loses the 60% of its evidence that the slice carries.
- **Correction:** "D5 decided by Mar 31; the chosen production-grade environment live and hardened by Fri Apr 30, 2027. If not, the slice runs on an interim environment the owner approves for commercial contract data (no personal data)." Ask for the local quote in Stage 0.

**F7. D15 is unpriced and its deadline is ambiguous.** Where: D15 and section 8.

- **What's wrong:** "during design, before R1b build" spans a year. If the books stay in the current system, the integration or reconciliation that implies has no cost row.
- **Correction:** deadline Wed Mar 31, 2027. Add an "accounting integration: unpriced, sized by the accountant's quote" line on both paths.

**F8. The comparison stops in February 2030, but the commitments don't.** Where: D17 and section 18.

- **What's wrong:** in-house commits to permanent salaries, external to a support contract. Neither annual run cost after 2030 is shown. From the plan's own rows: in-house is about $160k to $405k a year (owners $95k to $238k, rota about $55k to $138k, partner about $10k to $30k). External is about $145k to $420k a year (support $75k to $220k, 24/7 placeholder about $55k to $138k, reviewer about $15k to $60k). They're level, so D17 doesn't flip. The v16 fallback upgrade and R4 also fall after the window.
- **Correction:** add one line, "steady-state run cost after Feb 2030", with these ranges.

**F9. Squads on the in-house path aren't defined.** Where: sections 6 to 7 and D9.

- **Correction:** D9 names who staffs the rollout squad, the build squad and the copilot track on the chosen path. On in-house, state which items the owners carry and which go to row 4 hires or the partner.

**F10. The D11 prototype list tests a superseded signature.** Where: D11 in section 9, and the owner authorization.

- **What's wrong:** both say "the PIN-and-hash signature". The design is now a per-signer key pair in secure hardware, unlocked by PIN, with attestation and a canonical format.
- **Correction:** reword it, and note the change to the owner. The guardrails are unchanged.

**F11. The open-items list misses decisions.** Where: section 19, item 1.

- **What's wrong:** it lists D1, D2, D5, D7, D8, D9, D10 and D13 to D17. It leaves out D12, which gates the R1 build, and D3, D4 and D6.
- **Correction:** "all decisions except D11".

**F12. The governance signatures don't line up.** Where: D17 row, section 19, and the authorization file.

- **What's wrong:** the D17 decision owner is the GM, but the plan wants the owner's written yes. The authorization file has the delegate's name as a placeholder and no signature, and lists D1 to D16 only.
- **Correction:** state whether the GM and the owner are the same person. If not, both sign D17. Have the owner sign the authorization with the delegate named, add D17 and the role of pulling the tripwire, and record that until D1 every spend is approved case by case.

**F13. Slip cost and the payroll anchor are missing.** Where: the slip rule.

- **Correction:** "each month of slip costs about $12k to $29k before buffer on the in-house path (owners $8k to $20k plus PM $4k to $9k); on external, per the contract's standby terms. If R2 slips past Oct 2029, payroll goes live in January 2031."

**F13b. Replica routing is described as automatic.** Where: section 2.

- **Correction:** move the opt-in routing rule, the CI test and the replica-lag check from P6 and the log into the main text.

### Low

- **F14. In-house owners stop in January 2030, but the window runs to February 2030.** Where: rows 9 and 16. Add the 37th month: $293k to $734k. Applied throughout section 2.14. In-house is $1.32M to $3.67M buffered with the reserve, and the gaps become 17% to 21% and 10% to 13%. D17 is unchanged.
- **F15. The in-house 2030 cash row omits the R3 rollout tail and the second owner month.** Where: yearly table. Corrected to $38k to $85k. The column now sums to about $1.06M to $2.89M.
- **F16. A 10-character fingerprint can be brute-forced in about 15 hours on one GPU.** Where: DD-02 and section 2. Use 12 characters minimum, or a QR code of the full hash.
- **F17. The hosting line names four servers.** Where: line 13 and row 6. Confirm the replica, Superset, MDM, Langfuse and the R3 readings store are included, or price them.
- **F18. Items not priced anywhere.** Where: section 8. The copilot's model hosting (D4), AI coding tooling for the owners (in-house only), and the internal revenue-baseline hours. List them as known exclusions.
- **F19. Hardware counts.** Where: line 12 and row 5. The R3 install covers 12 rigs but only 7 diodes are bought (5 more cost $26k to $131k). The implied tablet budget of $30k to $100k buys 20 to 33 ATEX units at $1.5k to $3k. The low end is below 24 units if D12 adopts a second tablet per rig.
- **F20. Payroll cycles.** Where: section 6. Change "two to three pay cycles" to "two monthly cycles", or start in October.
- **F21. Wave 2 can't be a mix.** Where: section 7. See section 2.3.
- **F22. The header and footer say "the design phase has begun".** Where: front matter. Design starts in February 2027. Change to "Stage 0 is under way".
- **F23. The interim rule and RP 4G.** Where: section 4. Name every record R1 doesn't hold, and say which release owns API RP 4G inspections.
- **F24. Thin lines.** Where: section 8. Legal at $5k to $15k now has to cover the D16 contract reviews. Training at 1,100 hours works out to about 11.5 hours per crew per release (2 crews × 12 rigs × 4 releases). Re-quote both in design.
- **F25. The external technical reviewer's period isn't stated.** Where: row 9 external. $40k to $165k matches about 2.8 years at 0.3 to 0.5 of a person. State the months.
- **F26. Two deadlines fall on likely non-working days.** January 15, 2027 is a Friday and January 31, 2027 is a Sunday. If either is a non-working day for your office, set the working day before.
- **F27. Cosmetic.** Schedule row number 14 is used twice (copilot and R4). The logs still fill most of the document.
- **F28. R3 readiness.** The IEC 62443 target security level and zone model aren't defined, and D16 comes too late for contracts signed in the meantime. See section 2.6.

### What I re-verified and found correct

- **Build lines and hours:** every line at $22/$55 and $45/$100. The v4 total is 16,040 hours. The $785k to $2.26M total and the hours range of about 30,100 to 34,200 are right.
- **Like-for-like rows:** all 13 rows on both paths, the totals before buffer, the buffered totals, the MIDs and the percentages. The worst case ($1.57M to $4.45M) and the external yearly table (exact) are right.
- **Tripwire derivation:** 7,875 hours is 30% to 34%. At 35% it would overrun capacity by 175 to 1,225 hours, so 30% is correct.
- **Smaller figures:** the owner rate (2,160 hours × rate), external support (26 months at $75k to $220k a year), hosting (36 × $578 to $812), the diode conversion, the pilot-score weights (100%), the waves (3 + 4 + 4 = 11), and the fingerprint bit counts.
- **The migration bound** of 93.8% is right.
- **All 37 month-to-date mappings** are right.
- **Weekdays:** Tuesday Dec 8, Tuesday Dec 15, Wednesday Mar 31, Wednesday Jun 30 and Tuesday Aug 31 are all correct.

## 5. Open owner approvals and actions before Dec 8

### Needs the owner's yes

1. **D17**, on the v3.13 figures, read against the F1 break-even. Tuesday, Dec 8.
2. **Item 7, freeze wording:** "end of design". By Dec 8.
3. **Item 8, TEE rule:** accept TEE-backed keys, or require StrongBox and limit the tablet choice. By Dec 8, or at the latest with D8 and D13 on Mar 31.
4. **The signed authorization**, with the delegate named and D17 and the tripwire role added (F12). By Dec 8.
5. **The v3.13 corrections**, especially F3 (option a or b), F4 (regression gate), F6 (D5 live date) and F10 (D11 wording). By Dec 15, alongside D9.
6. **The remaining decisions:** D9 on Dec 15. D2 and D6 on Jan 15. D3 on Jan 31. D1, D5, D7, D8, D10, D12, D13 and D15 on Mar 31, 2027. D14 in Nov 2028, D16 per F28, D4 in Jan 2028. Slice data loading is approved with the design on Mar 31.

### Actions before Dec 8 (today is Friday, Dec 4)

| Action | Who | By |
|---|---|---|
| Shortlist or market check for the two senior Frappe owners, with salary asks and start dates | Build lead | Mon Dec 7 |
| Issue v3.13 with the corrections in section 4 | Build lead | Mon Dec 7 |
| Ask for the pre-qualified vendor quote with a 24/7 SLA, plus quotes from the Frappe partner, lawyer, accountant, payroll specialist, security firm and a local hosting provider | Build lead (authority to request quotes exists) | Requests out by Tue Dec 8 |
| Confirm the D17 date and who signs (GM, owner, or both) | Owner | Mon Dec 7 |
| One-line yes on items 7 and 8 | Owner | Tue Dec 8 |
| Sign the owner authorization | Owner | Tue Dec 8 |
| Sign D17 in writing | GM and owner | Tue Dec 8 |
| Name the delivery team, product owner and squads (D9) | GM | Tue Dec 15 |
| Pick legal counsel (D5 and D15 depend on the advice) | Owner | **Gap:** no date in the plan. I suggest Fri Jan 15, 2027 |
| Revenue baseline under way on the invoices already held | Finance, contracts | Now, finishing with D3 |

## 6. Gaps where the sources say nothing

- Whether a hiring shortlist or market check exists.
- Whether the GM and the owner are the same person.
- Whether the owner authorization was ever signed, and who the delegate is.
- Legal counsel: chosen or not.
- The Libyan payroll rules themselves, and whether the tax year is the calendar year.
- R4's share of the 11,200 development hours, and who builds R4 after February 2030.
- Where fuel consumption is recorded.
- The full list of prototypes P1 to P7, and of the DD documents beyond DD-02 and DD-11.
- The IEC 62443 target security level.
- The cost of the copilot's model hosting, of AI coding tooling, and of the D15 accounting integration.
- The "Beating DIOS" blueprint.
