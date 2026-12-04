import frappe

no_cache = 1


def get_context(context):
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/login?redirect-to=/rig-platform"
        raise frappe.Redirect
    context.no_header = 1
    context.title = "Rig platform"
    context.csrf_token = frappe.sessions.get_csrf_token()
