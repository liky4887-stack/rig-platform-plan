# Backup and restore drill (owner-added, roadmap C7)

Status: the BACKUP half is checked by a real-site test (test_backup_contains_the_app_tables: a database dump exists and holds the Daily Report and Controlled Document tables; v33 showed a test row is NOT visible to the dump because the test data is uncommitted, so rows are not asserted). The RESTORE half below is a written procedure. It is NOT measured in CI (I did not guess the restore commands of the CI tool). OPEN.

Internal use only. Run the drill on a COPY site, never on the live one.

1. Backup the live site: `bench --site <live> backup --with-files`. Files land in `sites/<live>/private/backups/` (database dump `.sql.gz`, public and private file archives).
2. Check the System health page: "Age of last backup" must show hours, not "unknown".
3. Create a scratch site: `bench new-site restore-drill.local --admin-password <temp>`.
4. Restore into it: `bench --site restore-drill.local --force restore <dump>.sql.gz --with-public-files <public>.tar --with-private-files <private>.tar`.
5. `bench --site restore-drill.local migrate`, then compare: number of Rig (expect 12), Daily Report, Controlled Document, and open one signed report: its fingerprint must equal the live one.
6. Delete the scratch site: `bench drop-site restore-drill.local`.
Record the date, the counts and who ran it. A backup that was never restored is not proven (INFERENCE from common practice).
Source for the command names: Frappe bench CLI (backup, restore, new-site, drop-site). Not re-read from the docs in this build: check `bench --help` on your version.

v41: the CI workflow has a step 'Backup and restore drill' (never fails the job). It backs up shot_site, creates drill_site, restores the dump into it (`frappe restore --force`, via pilot) and prints live vs restored counts of Rig, Daily Report, Controlled Document into the artifact file drill.txt. The pilot restore options were not read before writing it (OPEN); drill.txt shows what worked. Source for restore: https://docs.frappe.io/framework/user/en/bench/reference/restore (read: needs the database file path; files restore is separate).

v42: the v41 drill (MEASURED in its log): backup worked, drill_site was created, restore stopped at the prompt "MySQL root password:". Fix: the step passes `--db-root-username` and `--db-root-password` from step env (documented flags, https://docs.frappe.io/framework/user/en/bench/reference/restore, read). The value is the throwaway root of the CI MariaDB service container (already in the workflow), not a real credential. The step also prints `restore --help` so the installed options are in drill.txt.
