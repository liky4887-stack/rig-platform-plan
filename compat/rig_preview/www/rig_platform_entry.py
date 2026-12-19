import frappe
from rig_platform.animated_rigs import _brand_image, permitted
from rig_platform.preview_glass import doorway_file

no_cache = 1


def get_context(context):
    if frappe.conf.get('rig_animated_preview') is not True:
        frappe.throw('Not available', frappe.DoesNotExistError)
    if frappe.session.user != 'Guest':
        if frappe.conf.get('rig_operations_pilot') is True:
            from rig_platform.operations_api import _grants
            if _grants(required=False):
                frappe.local.flags.redirect_location = '/rig-platform-operations'
                raise frappe.Redirect
        if not permitted():
            frappe.throw('Not permitted', frappe.PermissionError)
        frappe.local.flags.redirect_location = '/rig-platform-animated?quality=source&entry=records'
        raise frappe.Redirect
    frappe.local.response_headers['Cache-Control'] = 'private, no-store'
    context.no_header = 1
    context.real_doorway = doorway_file() is not None
    context.entry_brand = _brand_image() if context.real_doorway else None
