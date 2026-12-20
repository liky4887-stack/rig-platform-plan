"""Preview diagram records, with a narrow new-entry grant separate from Frappe Desk."""
import json
import math

import frappe
from rig_platform.animated_rigs import _approved_slots, _guard

# The role itself gives no native DocType create, submit, delete, export or administration rights.
ENTRY_ROLE = 'Rig Diagram Entry'
# Only ordinary fields are accepted. Signed fields, statuses that close cases, stock counts,
# costs, attachments, approval fields, record IDs and posted ledgers never come from this form.
TIME = ('start_time', 'end_time', 'operation_code', 'remarks')
CREW = ('crew_position', 'employee_number', 'crew_name', 'hours', 'injured_initially', 'injured_this_tour')
WRITE = {
    'Daily Report': ('report_date', 'report_number', 'well_name', 'operator_company', 'contractor_company', 'toolpusher', 'tour',
                     'tour_start', 'tour_end', 'hours_contractor_dp', 'hours_operator_dp', 'hours_without_dp',
                     'hours_standby', 'days_since_lta', 'activities', 'crew'),
    'Controlled Document': ('title', 'doc_kind', 'revision', 'valid_until'),
    'Crew Certificate': ('person_name', 'certificate_kind', 'expiry_date'),
    'Crew Member': ('person_name', 'position', 'status'),
    'HSE Incident': ('incident_date', 'incident_kind', 'lost_days', 'description'),
    'Maintenance Rule': ('equipment', 'interval_hours', 'last_service_date'),
    'Repair Log': ('repair_date', 'equipment', 'downtime_hours', 'repair_note'),
    'Spare Part': ('part_code', 'part_name'),
}
SCOPED_READ = {
    'Daily Report': ('report_number', 'report_date', 'tour', 'docstatus'),
    'Controlled Document': ('title', 'doc_kind', 'revision'),
    'Crew Certificate': ('person_name', 'certificate_kind', 'expiry_date'),
    'Crew Member': ('person_name', 'position', 'status'),
    'HSE Incident': ('incident_date', 'incident_kind', 'incident_status'),
    'Maintenance Rule': ('equipment', 'interval_hours', 'last_service_date'),
    'Repair Log': ('repair_date', 'equipment', 'downtime_hours'),
    'Spare Part': ('part_code', 'part_name'),
    'Rig Hours Entry': ('entry_date', 'hours'),
    'Rig Status Change': ('status', 'changed_at'),
    'Rig Maintenance Order': ('item', 'quantity', 'docstatus'),
    'Rig Maintenance Reversal': ('maintenance_order', 'docstatus'),
}
REFERENCE_READ = {
    'IADC Code': ('code', 'code_kind', 'title'),
    'Code Class': ('code', 'activity_class'),
    'Rate Tier': ('tier_name',),
    'WITSML Curve Map': ('platform_field', 'mnemonic'),
}
RIG_FIELDS = ('rig_name', 'current_status', 'rig_type', 'location')
PROCESS = {'Automation Report', 'Copilot Proposal'}
PARTS = {'Daily Report Activity': 'activities', 'Daily Report Crew': 'crew'}
CATALOG = set(SCOPED_READ) | set(REFERENCE_READ) | PROCESS | set(PARTS) | {'Rig'}


def _check_rig(rig):
    _guard()
    if not isinstance(rig, str) or not rig or len(rig) > 140 or not frappe.has_permission('Rig', 'read'):
        frappe.throw('Not permitted', frappe.PermissionError)
    rows = frappe.get_list('Rig', filters={'name': rig}, fields=['name'], limit_page_length=1)
    mapping = frappe.conf.get('rig_preview_slots')
    # Validate against the entire map, not just one requested key, so ambiguous double assignments are denied.
    assignments = _approved_slots(mapping, rows)
    if not assignments or not frappe.has_permission('Rig', 'read', doc=rig):
        frappe.throw('Not permitted', frappe.PermissionError)


def _public_fields(doc_type, names):
    meta = frappe.get_meta(doc_type)
    out = []
    for name in names:
        f = meta.get_field(name)
        if f.fieldtype == 'Table':
            out.append({'key': name, 'label': f.label, 'kind': 'rows', 'required': False,
                        'fields': _public_fields(f.options, TIME if name == 'activities' else CREW)})
            continue
        if f.fieldtype not in ('Data', 'Small Text', 'Select', 'Date', 'Datetime', 'Float', 'Int', 'Check'):
            frappe.throw('Unexpected field type')
        out.append({'key': name, 'label': f.label, 'kind': f.fieldtype, 'required': bool(f.reqd),
                    'options': f.options.splitlines() if f.fieldtype == 'Select' and f.options else []})
    return out


def _allowed_write(doctype):
    return (frappe.conf.get('rig_diagram_entry_enabled') is True and doctype in WRITE
            and ENTRY_ROLE in frappe.get_roles() and frappe.has_permission(doctype, 'read'))


@frappe.whitelist(methods=['GET'])
def panel(rig, point):
    _check_rig(rig)
    if point not in CATALOG:
        frappe.throw('Not available', frappe.DoesNotExistError)
    parent = 'Daily Report' if point in PARTS else point
    reply = {'status': 'guarded', 'rows': [], 'form': [], 'part': PARTS.get(point)}
    if parent in PROCESS or not frappe.has_permission(parent, 'read'):
        return reply
    fields = RIG_FIELDS if parent == 'Rig' else SCOPED_READ.get(parent, REFERENCE_READ.get(parent, ()))
    filters = {'name':rig} if parent == 'Rig' else {'rig':rig} if parent in SCOPED_READ else None
    reply.update(status='available', rows=frappe.get_list(parent, filters=filters, fields=['name', *fields],
                                                        order_by='creation desc', limit_page_length=35),
                 form=_public_fields(parent, WRITE[parent]) if _allowed_write(parent) else [])
    return reply


def _values(payload, fields, depth=0):
    if not isinstance(payload, dict) or set(payload) - {f['key'] for f in fields}:
        frappe.throw('Unsupported entry field', frappe.ValidationError)
    out = {}
    for f in fields:
        key = f['key']
        if key not in payload or payload[key] is None or payload[key] == '':
            if f['required']:
                frappe.throw(f'{f["label"]} is required', frappe.ValidationError)
            continue
        value = payload[key]
        kind = f['kind']
        if kind == 'rows':
            if depth or not isinstance(value, list) or len(value) > 60:
                frappe.throw('Too many rows', frappe.ValidationError)
            value = [_values(row, f['fields'], 1) for row in value]
        elif kind in ('Int', 'Check', 'Float'):
            ok = type(value) is int if kind in ('Int', 'Check') else type(value) in (int, float)
            if not ok or not math.isfinite(value) or abs(value) > 1e9 or (kind == 'Check' and value not in (0, 1)):
                frappe.throw(f'{f["label"]} is invalid', frappe.ValidationError)
        elif not isinstance(value, str) or len(value) > (1500 if kind == 'Small Text' else 140) or (kind == 'Select' and value not in f['options']):
            frappe.throw(f'{f["label"]} is invalid', frappe.ValidationError)
        out[key] = value
    return out


@frappe.whitelist(methods=['POST'])
def save(rig, point, entry):
    _check_rig(rig)
    if not _allowed_write(point):
        frappe.throw('Not permitted to save this type', frappe.PermissionError)
    if not isinstance(entry, str) or len(entry) > 32_000:
        frappe.throw('Entry is too large or malformed', frappe.ValidationError)
    try:
        value = json.loads(entry)
    except (ValueError, RecursionError):
        frappe.throw('Entry is malformed', frappe.ValidationError)
    fields = _public_fields(point, WRITE[point])
    values = _values(value, fields)
    if point == 'Maintenance Rule' and values['interval_hours'] <= 0:
        frappe.throw('Interval must be positive', frappe.ValidationError)
    doc = frappe.get_doc({'doctype':point, **values, 'rig':rig})
    # Only this role-checked, rig-checked, allowlisted insert may bypass Desk create flags.
    # Real Frappe controller validation, audit owner and transaction handling still run.
    doc.insert(ignore_permissions=True)
    return {'name':doc.name, 'docstatus':int(doc.docstatus)}
