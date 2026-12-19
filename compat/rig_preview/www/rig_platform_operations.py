"""This standalone route is only mounted in a paired private release."""
import frappe
from rig_platform import operations_api

no_cache = 1


def get_context(context):
    if frappe.conf.get('rig_operations_pilot') is not True:
        frappe.throw('Not available', frappe.DoesNotExistError)
    if frappe.session.user == 'Guest':
        frappe.local.flags.redirect_location = '/login?redirect-to=/rig-platform-operations'
        raise frappe.Redirect
    operations_api._grants()
    frappe.local.response_headers['Cache-Control'] = 'private, no-store'
    context.no_header = 1
    context.csrf_token = frappe.sessions.get_csrf_token()
