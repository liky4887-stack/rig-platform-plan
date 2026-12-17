from urllib.parse import urlencode

import frappe
from rig_platform.animated_rigs import enhanced_landscape_ready, loading_brand, media_ready, permitted, portrait_track, source_tracks

no_cache = 1


def get_context(context):
    if frappe.conf.get("rig_animated_preview") is not True:
        frappe.throw("Not available", frappe.DoesNotExistError)
    if frappe.session.user == "Guest":
        args = frappe.local.request.args
        flags = {key: args.get(key) for key in ("view", "_rig_track") if args.get(key) in {"portrait", "landscape"}}
        if args.get("quality") == "source":
            flags["quality"] = "source"
        if args.get("entry") == "records":
            flags["entry"] = "records"
        target = "/rig-platform-animated" + ("?" + urlencode(flags) if flags else "")
        frappe.local.flags.redirect_location = "/login?" + urlencode({"redirect-to": target}, safe="/")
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
