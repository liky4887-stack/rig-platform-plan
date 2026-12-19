# Native backup and restore

The GitHub CI drill is synthetic. In the [private backend test run of December 19](https://github.com/liky4887-stack/rig-platform-plan/actions/runs/50525836021), restoring the disposable site's database recovered matching counts: 12 Rig records, 4 Daily Reports, and 3 Controlled Documents. This is not a protected attachment restore test and not a company-data backup.

For any approved private company site:

1. Confirm the database and both public/private files are in scope. Take a native backup with files and retain the site settings and exact app/frontend versions in access-controlled storage. Never put the live media or backup secrets into Git.
2. Keep an independent encrypted recovery copy in the owner's approved destination. Verify the owner's recovery route before relying on it. Do not create new disk or cloud obligations without approval.
3. Restore in an isolated, access-controlled scratch site; never restore over the active site. Verify permitted record counts and actual usable attachments, restricted access, and representative linked records. Verify rollback before public or production changes.

See the [native restore command](https://docs.frappe.io/framework/user/en/bench/reference/restore). The project has not imported or backed up company records. Do not infer permission to access or restore from these notes.
