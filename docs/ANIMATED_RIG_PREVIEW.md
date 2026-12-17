# Native animated rig preview

This is a candidate inside the existing Frappe app. `/rig-platform-animated` and `/rig-platform` are on the same instance and use the same Frappe session. The old operations page and all native create, submit, approval, and persistence behavior are unchanged. This branch does not change the home route or deploy anything.

## Enable only on a private staging instance

1. Use a supported Frappe/ERPNext v16 host with MariaDB 11.8, Redis, HTTPS, and private backups. Install this revision of `rig_platform` alongside ERPNext and its dependencies. Do not replace a production site to try this.
2. Use approved native identities and roles. The animated page admits the existing internal Rig roles and System Manager only; Frappe DocType and document read permissions still govern each record. The page uses only native, same-origin GET endpoints. Do not add a database or service credential to browser code. Owner-only preview requires that the private staging instance and its accounts are restricted to the intended owner.
3. If authorized, stage `first.webp`, `000.webp` through `248.webp`, and `terminal.png` in the site's `private/rig_animated_media/` directory. These are the existing review tiles for the approved master; never put them in an app's public folder, source control, a CI artifact, or a shared bucket. The app serves each file only after session and role checks with explicit no-store headers. It fails closed if the private preview flag is off. No footage renders if the media set is incomplete.
4. Enable the `rig_animated_preview` boolean in the private site's configuration. Open `/rig-platform-animated` via the authenticated same origin. No new provider account or live site change follows from this local branch. Before approving any real link, verify guest login redirect; unauthenticated and unrelated roles cannot fetch a frame or record; the old operations path and saves still work; and the owner can open authorized records on a phone.

## Record semantics

- Fleet membership comes from permitted `Rig` records; no twelve-rig assumption or fallback values are shown.
- Documents and spare parts are rig-level. Maintenance Rules and Maintenance Orders appear under a component only if linked to the exact same native Asset ID. No guessed mapping from the film or a part label. Existing rig-level data is still visible in the unfiltered view.
- The `Spare Part.on_hand` value is shown as a recorded count only for non-Item-linked records. Linked Item quantities are not verified by an unscoped warehouse sum or legacy fallback. A scoped, permission-checked Item/warehouse association and policy must be verified before rendering those ERPNext quantities as current stock. A Maintenance Order quantity describes that order, not stock on hand.
- Display limits are explicit when results are truncated. A missing or restricted section stays empty/restricted. There is no demo seeding, direct SQL, custom account, credential, write endpoint, or live-data import associated with the preview.
