# Stage the separate Rig Platform frontend

This is an opt-in compatibility step. Nothing is moved in the checked-out backend tree, existing tracked assets remain available, and the running deployment does not switch by itself. Do not use a live path as the output directory.

1. Clone the private `liky4887-stack/rig-platform-frontend` alongside this backend. Check out the exact `revision` in `frontend.lock.json`.
2. From this repository, run `python scripts/stage_frontend_pair.py ../rig-platform-frontend ../rig-platform-paired-preview`.
3. Point an isolated, already-authorized Frappe test environment to `../rig-platform-paired-preview/apps/rig_platform`. Keep frontend checkout immutable for the lifetime of the stage. Use the existing native `/login`, session, same-origin APIs and staged private preview settings. The stage has no database, credentials, protected media files or preview fixture. Those already belong to the isolated site, not either repository or this staging package.
4. Verify `RIG_PAIR.json`, then test both pages, login/CSRF, Arabic and English, tour/records, and the denial paths. Keep the existing serving checkout intact for rollback. Switching the actual preview and removing tracked fallback files are separate actions.

The stage combines the backend's native route adapters and data with the frontend's versioned templates and browser assets. `compat/rig_preview` applies only to the generated stage, never the current serving tree. The pinned frontend can be updated only by an explicit new reviewed pairing.
