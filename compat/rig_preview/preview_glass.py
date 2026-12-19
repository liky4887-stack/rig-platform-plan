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


def visitor_entry():
    """Change only this preview's visitor GET. Preserve native Desk and recovery URLs."""
    from urllib.parse import urlsplit
    from werkzeug.exceptions import HTTPException
    from werkzeug.utils import redirect

    request = frappe.local.request
    if frappe.conf.get('rig_animated_preview') is not True or request.method not in ('GET', 'HEAD'):
        return
    if request.path not in ('/', '/login'):
        return
    if request.path == '/login':
        try:
            target = urlsplit(request.args.get('redirect-to', ''))
        except ValueError:
            target = urlsplit('')
        if not target.scheme and not target.netloc and (target.path == '/desk' or target.path.startswith('/desk/')):
            return
    location = '/rig-platform-entry'
    if request.args.get('_lang') == 'en':
        location += '?_lang=en'
    response = redirect(location, code=302)
    response.headers['Cache-Control'] = 'private, no-store'
    raise HTTPException(response=response)


def doorway_file():
    """One opt-in still behind the outer private Codespaces gate; no other frame is guest readable."""
    import os
    from pathlib import Path
    import re

    origin = os.environ.get('RIG_PREVIEW_HTTPS_ORIGIN', '')
    request = getattr(frappe.local, 'request', None)
    if (frappe.conf.get('rig_animated_preview') is not True or not request or
            not re.fullmatch(r'https://rig-platform-private-preview-[a-z0-9]+-8163\.app\.github\.dev', origin) or
            request.host_url.rstrip('/') != origin):
        return None
    path = Path(frappe.get_site_path('private', 'rig_entry_doorway.webp'))
    try:
        if path.is_symlink() or not path.is_file() or not 20 <= path.stat().st_size <= 140_000:
            return None
        return path
    except OSError:
        return None


@frappe.whitelist(allow_guest=True, methods=['GET'])
def caravan_still():
    from werkzeug.wrappers import Response

    path = doorway_file()
    if path is None:
        frappe.throw('Not available', frappe.DoesNotExistError)
    with path.open('rb') as file:
        data = file.read(140_001)
    if len(data) > 140_000 or data[:4] != b'RIFF' or data[8:12] != b'WEBP':
        frappe.throw('Not available', frappe.DoesNotExistError)
    return Response(data, content_type='image/webp', headers={
        'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff',
        'Cross-Origin-Resource-Policy': 'same-origin', 'X-Robots-Tag': 'noindex, nofollow',
    })
