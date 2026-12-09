# Roadmap: everything added to the plan (never deleted)

Source: owner voice 5:50 PM, 5:55 PM and 5:56 PM Dec 4 2026 (relayed by main) and `rig-ideas-d91784bf.md`. Internal use only, never sold. Labels: BUILT (code in the repo, tests exist), MEASURED (the Actions run page of the same SHA shows it), INFERENCE, OPEN. Nothing below is MEASURED until main relays the run page. Order is by value (INFERENCE, my judgement); the owner decides.

## A. From the review (done)
Setup flow, overview, fleet, reports, proposals, schedule, decisions and actions, billing summary, tablet form with offline queue, daily and weekly automation. See README.

## B. Owner-added list, with status
| # | Item | Status | Next step |
|---|---|---|---|
| 1 | NPT and utilisation with IADC codes | BUILT: Code Class mapping, KPI page, 34 IADC main codes imported (titles only) | Owner fills the class mapping. Sub-codes need the code set v2.0 read in full |
| 2 | Locked reports, audit trail | BUILT: submit lock, Version log, reopen reason | Different-person approval only if the owner asks (review L59 says the company man signs) |
| 3 | Billing and ERPNext invoice drafts | BUILT: summary, parallel run, draft Sales Invoice endpoint (never submitted) | Real-site proof needs a site with Company, Customer, Item. Owner supplies rates |
| 4 | Maintenance by hours | BUILT: Maintenance Rule on signed-report hours (proxy) | Equipment run-hours source (OPEN). Auto work orders and ERPNext Asset Maintenance when the asset list exists |
| 5 | Spares and reorder | BUILT: Spare Part, optional ERPNext Item link reading Bin | Material Request on reorder (needs ERPNext warehouses, OPEN) |
| 6 | Crew certificates | BUILT: Crew Certificate, expiry alerts | "Can this person work on this rig" check |
| 7 | Offline tablet extras | BUILT now: draft autosave, last-synced line. NOT built: photo attach, one-writer-per-shift rule, offline signing | Photos need a storage decision; signing offline stays OPEN (L59) |
| 8 | HSE | BUILT: HSE Incident log, counts, lost days, days since lost time, alerts | Permits and JSA forms. Rates (TRIR) need total hours worked, no source yet |
| 9 | KPI dashboard | BUILT: utilisation and NPT per rig and fleet | Metres per hour and cost per metre need depth data. Insights, Metabase or Superset: separate services, owner picks one |
| 10 | Decision overdue alerts | BUILT (v20) | |
| 11 | Schedule and Gantt | BUILT (v16) | Rig moves, maintenance windows and crew rotation as rows |
| 12 | Exports | (v28 adds an Excel file: stdlib .xlsx writer, read back and parsed locally, NOT opened in Excel; weekly pack email is opt-in, off by default, site config rig_platform_email_pack) BUILT v24 (UNMEASURED on the real site): Arabic-first print format; reports CSV (UTF-8 BOM, formula guard); per-report DRAFT DDR Plus style XML following IADC XML Guide v1.0 draft section 4.14 (activity path), codes below operation level written as 0, well/wellbore uids left out; weekly management pack as PDF (Frappe engine, needs wkhtmltopdf on the site). NOT built: real XSD validation (the IADC schema download is behind a form, OPEN), Excel file (CSV opens in Excel), pack email delivery (OPEN), other DDR sections | Source: https://iadc.org/wp-content/uploads/2019/01/DRAFT-IADC_DDR_Plus_XML_Guide_v1.0-1-24-20191.pdf |
| 13 | WITSML import | BUILT v26 as a READ-ONLY PREVIEW (UNMEASURED on the real site): stdlib reader for WITSML 1.x log XML, per-curve count/min/max/last, refuses DOCTYPE/ENTITY, 2 MB cap, nothing stored. NOT built: mapping curves to depth, hook load, hours (needs a sample from the owner's source, OPEN), ETP/live streaming, WITSML 2.x (EnergyML), storing values | Schema page: https://energistics.org/sites/default/files/schema/WITSML_v1.4.1.1_Data_Schema_with_Raster_v1.0/witsml_v1.4.1.1_data/doc/schema/cs_logData.html. No third-party parser used (so no parser licence question). |
| 14 | Predictive maintenance, rule-based | BUILT: repeat-failure rule (3 in 90 days) and repair cost per rig | ML only after months of data |
| 15 | Document control and client portal | BUILT v26 (UNMEASURED): Controlled Document DocType (kind, revision, valid until, rig, file, visible-to-client; Frappe version tracking), documents page with expiry status, read-only role Rig Client (no desk access) that sees only client-visible documents and one nav item. NOT built: approval workflow for revisions, client access to reports, e-signature on documents, a separate public website | Frappe Drive not used (AGPL concern is dropped by the owner, but not needed) |

## C. Beyond the list (my proposals, INFERENCE, for the owner to approve or drop)
1. [BUILT v23, UNMEASURED on the real site] System health page (offline queue is browser-side, so not shown; that part is NOT built): scheduler last run, last roll-up age, pending offline queue, backup age. High value for a system that runs itself.
2. [BUILT v23, UNMEASURED] Data import wizard (also Spare Part; check then insert, all or nothing, System Manager only): CSV import for rigs, rate tiers, code classes, crew certificates (the owner-pending data goes in fast).
3. [BUILT v23 landing, v28 short lists on the My work page, UNMEASURED] Role-based home: each role lands on its own short list (company man: today's reports; approver: pending proposals and alerts).
4. Weekly management pack: the weekly roll-up as an Arabic PDF, sent on a fixed weekday (needs an email account).
5. [BUILT v30 as a CHANGE LOG (field names only), UNMEASURED; read access is NOT logged] Access log and permission report: who saw or changed signed reports (Frappe has the logs; a page makes them usable).
6. [BUILT v30 on the System health page, not in the roll-up, UNMEASURED] Data-quality per rig (components and a plain average).
7. [PARTLY v30: backup half tested, restore half written in docs/BACKUP_DRILL.md and NOT measured] Backup and restore drill.
Built next in this order if approved: 1, 2, 3.

## D. Offline photos (owner decision 6:42 PM: 1280 px, IndexedDB queue, attach to the draft after sync, max 5 per report)
BUILT v29, UNMEASURED on the real site. public/js/photos.js (resize + IndexedDB queue + upload), logic/photos.py (server rules: JPEG signature, 1.5 MB cap, slot 0..4, max 5, duplicate answer on resend), api.attach_photo (private File on the DRAFT report only; signed reports answer "locked").
NOT built: viewing photos on the Reports page or in the print format (they are in the report's attachments in the desk), EXIF/GPS stripping (the canvas redraw drops EXIF in practice, INFERENCE, not tested), photos on a signed report.

Photos on the reports list (count column) and on the Arabic print format (count and file names, not images, because private files need a login) BUILT v30, UNMEASURED.

v31 (this package):
- Asset-based maintenance: Maintenance Rule has an optional Asset link (ERPNext Asset). Hours still come from signed daily reports, not from the Asset. BUILT, UNMEASURED.
- WITSML curve map: DocType WITSML Curve Map (platform field to mnemonic). The preview shows min/max/last of mapped curves, "not found" when absent, no unit conversion. No real mapping is shipped (OPEN, needs the owner's source sample). Demo mapping uses a SYNTHETIC sample (data/synthetic/witsml-synthetic-sample.xml), invented by the builder. BUILT, UNMEASURED.
- BI hosting: docs/BI_DEPLOY.md, read-only notes, NOT MEASURED.

v41: restore step in CI (C7, drill.txt), photo rejection messages on the tablet, KPI card and Gantt label CSS (UNMEASURED until screenshots), invoice draft test checks income account, cost center and price list. Item 6 (photos as images in print) is NOT built: it needs an owner decision on private file exposure.

## E2. Naqla restyle (owner voice 2026-12-09, go from main)
BUILT v45, UNMEASURED on the real site. The whole UI (all 18 pages, one CSS file, zero JS changes) now uses the four Naqla sites' design language: white ~80% + one accent, Fernly tokens (1px ink-tinted borders, hard offset card shadow -5px 6px 0 family, radii 16/24px, soft status tints), Readex Pro self-hosted woff2 (the same OFL files the four sites serve; Arabic + Latin), no Thmanyah, Arabic RTL default with English switch unchanged. Accent picked by the builder (main delegated the choice): Khatm sky blue (#3986b4 family, ink #0c202e, tint #eaf6fc); it keeps warn/bad statuses unmistakable, unlike a gold or bronze accent. Status colors stay semantic (green/amber/red) tuned to the family. Sources are cited in the header comment of public/css/rig.css. NOT changed: any behavior, page, route or API. OPEN: the owner may want another of the four accents; swapping is four CSS variables.

## E. Standalone rigs dashboard (owner's sketch, dated 2026-12-03, received 2026-12-09)
BUILT v43, UNMEASURED on the real site (v44 adds CI proof: one screenshot and one content check per tree panel, not only the default Books panel). The sketch: Rigs root; equipment (Books, Parts, PMs); crew (on board, off rig); then Location, Status, Type, MR History; note "Easy Backend". Mapping decided with main: one new page in this repo (not a new system; Frappe stays the easy backend), Books = Controlled Document, Parts = Spare Part, PMs = Maintenance Rule, MR History = Repair Log, crew split = new Crew Member DocType (the rig link is always the home rig; the on board / off rig split comes from the status field, main's decision 2026-12-09 after the v44 red), Location and Rig type = new fields on Rig. The Rig type option list (Land, Jack-up, Drillship, Other) is a default set, OPEN until the owner gives his fleet's types. NOT built: editing from the tree page (read-only; the desk edits), rig photos on the tree.
