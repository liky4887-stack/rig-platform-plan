import frappe
from rig_platform.animated_rigs import media_ready, permitted

no_cache = 1


def get_context(context):
    if frappe.conf.get("rig_animated_preview") is not True:
        frappe.throw("Not available", frappe.DoesNotExistError)
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/login?redirect-to=/rig-platform-animated"
        raise frappe.Redirect
    if not permitted():
        frappe.throw("Not permitted", frappe.PermissionError)
    context.no_header = 1
    context.title = "Rig Platform"
    context.has_film = media_ready()
