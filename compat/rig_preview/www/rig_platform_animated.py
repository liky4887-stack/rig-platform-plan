import frappe
from rig_platform.animated_rigs import enhanced_landscape_ready, loading_brand, media_ready, permitted, portrait_track, source_tracks

no_cache = 1


def get_context(context):
    if frappe.conf.get("rig_animated_preview") is not True:
        frappe.throw("Not available", frappe.DoesNotExistError)
    if frappe.session.user == "Guest":
        args = frappe.local.request.args
        frappe.local.flags.redirect_location = '/rig-platform-entry' + ('?_lang=en' if args.get('_lang') == 'en' else '')
        raise frappe.Redirect
    if frappe.conf.get('rig_operations_pilot') is True:
        from rig_platform.operations_api import _grants
        if _grants(required=False):
            frappe.local.flags.redirect_location = '/rig-platform-operations'
            raise frappe.Redirect
    if not permitted():
        frappe.throw("Not permitted", frappe.PermissionError)
    frappe.local.response_headers["Cache-Control"] = "private, no-store"
    context.csrf_token = frappe.sessions.get_csrf_token()
    context.no_header = 1
    context.title = "Rig Platform"
    context.has_film = media_ready()
    context.portrait_track = portrait_track()
    context.loading_brand = loading_brand()
    context.has_enhanced_landscape = enhanced_landscape_ready()
    context.source_tracks = source_tracks()
