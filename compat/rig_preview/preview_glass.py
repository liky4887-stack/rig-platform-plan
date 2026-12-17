"""Visual treatment for the native sign-in in the isolated Rig Platform preview."""
import frappe

from rig_platform.animated_rigs import _brand_image


def _native_preview_login():
    request = getattr(frappe.local, "request", None)
    return request and request.path == "/login" and frappe.conf.get("rig_animated_preview") is True


def set_login_language():
    if _native_preview_login() and frappe.local.request.method in ("GET", "HEAD"):
        frappe.local.lang = "en" if frappe.local.request.args.get("_lang") == "en" else "ar"


def apply_login_skin(context):
    if not _native_preview_login():
        return
    brand = _brand_image()
    return {
        **({"logo": brand} if brand else {}),
        "body_class": f"{context.get('body_class') or ''} rig-glass-login".strip(),
        "web_include_css": [*(context.get("web_include_css") or []), "/assets/rig_platform/css/rig-glass.css?v=warm-1"],
        "web_include_js": [*(context.get("web_include_js") or []), "/assets/rig_platform/js/rig-theme.js?v=1", "/assets/rig_platform/js/rig-login-language.js?v=warm-1",
                           "/assets/rig_platform/js/rig-vesper-optics.js?v=warm-1"],
        "boot": {**(context.get("boot") or {}), "lang": frappe.local.lang},
    }
