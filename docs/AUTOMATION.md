# Automation (v20)

Source: owner voice 5:47 PM Dec 4 2026, relayed by main. Rule-based Frappe scheduler jobs, no AI. Code: `rig_platform/jobs.py`, `rig_platform/logic/rollup.py`.

- Daily job: covers yesterday. Weekly job: the 7 days ending yesterday. Both write one Automation Report per kind and period (a rerun updates it and sends no second notification).
- Content: hours per rig (review L125), status mix, missing daily reports per operating rig and tour, unsigned draft aging, pending proposals, overdue decisions and actions, billing hours summary, data-quality checks (rig count vs 12, signed report without a 12 character fingerprint, hours on a rig that is not operating, billing rows without a rate).
- Notifications (Notification Log): Company Man gets missing reports and draft aging, Approver gets all alerts, Viewer none. INFERENCE: this split is mine, the review has no role list (owner-pending).
- Boundary (owner's): automation never signs a report and never approves a proposal, decision or action. A unit test and a real-site test check this.
- AI later: hook `rig_platform_rollup_observers` in hooks.py (list of dotted paths, called with a read-only copy of each summary; a failing observer never blocks the job). Empty now.
- INFERENCE: three tours per day per operating rig; draft alert threshold DRAFT_ALERT_DAYS = 2. Tracker status is as written in the review, not live.
- OPEN: the real role list, alert thresholds the owner wants, email delivery (needs an outgoing email account), whether weekly should run on a fixed weekday.
