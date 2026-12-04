app_name = "rig_platform"
app_title = "Rig Platform"
app_publisher = "rig-platform-plan"
app_description = "Custom Frappe app for the 12-rig platform plan. Pre-design-approval build; never edits core."
app_email = "noreply@example.invalid"  # OPEN: owner to supply
app_license = "UNLICENSED"  # OPEN: owner to choose
required_apps = ["frappe/erpnext"]  # follows frappe/hrms; the review names ERPNext v16 as the record (L44)

after_install = "rig_platform.setup.install.after_install"
