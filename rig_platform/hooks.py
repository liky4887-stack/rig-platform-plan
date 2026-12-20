app_name = "rig_platform"
app_title = "Rig Platform"
app_publisher = "rig-platform-plan"
app_description = "Custom Frappe app for the 12-rig platform plan. Pre-design-approval build; never edits core."
app_email = "noreply@example.invalid"  # OPEN: owner to supply
app_license = "UNLICENSED"  # OPEN: owner to choose
required_apps = ["frappe/erpnext"]  # follows frappe/hrms; the review names ERPNext v16 as the record (L44)

after_install = "rig_platform.setup.install.after_install"
after_migrate = "rig_platform.setup.install.after_install"  # idempotent: roles, IADC main codes, print format

# Rule-based automation (jobs.py). Nothing here signs or approves anything.
scheduler_events = {
    "daily": ["rig_platform.jobs.daily"],
    "weekly": ["rig_platform.jobs.weekly"],
}
# Hook for later AI monitoring: dotted paths of functions called with a read-only copy of each roll-up summary. Empty for now.
rig_platform_rollup_observers = []
permission_query_conditions = {"Controlled Document": "rig_platform.permissions.documents_conditions"}
has_permission = {"Controlled Document": "rig_platform.permissions.documents_has_permission"}

# Only affects Stock Entries created by the maintenance workflow; ordinary ERPNext vouchers keep their native behavior.
doc_events = {
    "Stock Entry": {
        event: "rig_platform.maintenance_record.protect_stock_entry"
        for event in ("before_update_after_submit", "before_cancel", "on_trash", "before_rename")
    }
}

# Cosmetic only; this overlay is used solely in the isolated preview pair.
update_website_context = "rig_platform.preview_glass.apply_login_skin"
before_request = ["rig_platform.preview_glass.visitor_entry", "rig_platform.preview_glass.set_login_language"]
