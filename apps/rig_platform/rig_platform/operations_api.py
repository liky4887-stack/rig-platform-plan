"""Explicit, feature-gated operations actions. Does not grant legacy Desk roles or post stock."""
import re
from uuid import UUID

import frappe
from frappe import _
from frappe.utils import getdate, now_datetime, nowdate

from rig_platform.logic.operations import (
    CATEGORIES, FLEET, JOBS, RIG_ONLY, Grant, decimal_quantity, dispatch_visibility,
    entry_options, qtext, roles_at, transition,
)

LOCATION, GRANT, REGISTRY = 'Rig Ops Location', 'Rig Ops Grant', 'Rig Ops Registry'
DISPATCH, ENTRY, USE = 'Rig Ops Dispatch', 'Rig Ops Entry', 'Rig Ops Use'
LIMIT = 100


def _deny():
    frappe.throw(_('Not permitted for this operation.'), frappe.PermissionError)


def _invalid(message):
    frappe.throw(_(message), frappe.ValidationError)


def _grants(required=True):
    if frappe.conf.get('rig_operations_pilot') is not True or frappe.session.user in ('Guest', 'Administrator'):
        if required:
            _deny()
        return ()
    current = frappe.get_all(GRANT, filters={'account': frappe.session.user, 'active': 1}, fields=['job', 'location'], limit_page_length=0)
    active = set(frappe.get_all(LOCATION, filters={'is_active': 1}, pluck='name', limit_page_length=0))
    grants = tuple({Grant(row.job, row.location or None) for row in current if row.job in JOBS
                   and (row.location in active or (not row.location and row.job in FLEET))})
    # Misconfigured multiple assignments fail closed by job. Camp Maintenance alone may have multiple assigned locations.
    grants = tuple(g for g in grants if g.job in FLEET or g.job == 'Camp Maintenance'
                   or sum(h.job == g.job for h in grants) == 1)
    if not grants and required:
        _deny()
    return grants


def _session_action():
    request = getattr(frappe.local, 'request', None)
    if request is None:
        if frappe.in_test:
            return
        _deny()
    if request.method != 'POST' or getattr(getattr(frappe.local, 'login_manager', None), 'user', None) != frappe.session.user:
        _deny()


def _identifier(value):
    if not isinstance(value, str) or not value or len(value) > 140 or '\x00' in value:
        _invalid('Invalid record selection.')
    return value


def _key(value):
    if not isinstance(value, str):
        _invalid('A request identifier is required.')
    try:
        parsed = UUID(value)
    except (ValueError, AttributeError):
        _invalid('A request identifier is required.')
    return parsed.hex


def _text(value, limit=900, optional=False):
    if not isinstance(value, str) or '\x00' in value:
        _invalid('Enter plain text.')
    norm = value.strip()
    if len(norm) > limit or (not norm and not optional) or '<' in norm or '>' in norm:
        _invalid('Enter plain text within the field limit.')
    return norm


def _day(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        _invalid('Enter the date as year-month-day.')
    try:
        date = getdate(value)
    except Exception:
        _invalid('Invalid date.')
    if date > getdate(nowdate()) or date.isoformat() != value:
        _invalid('The record date must not be in the future.')
    return date


def _qty(value):
    try:
        return qtext(decimal_quantity(value))
    except ValueError as e:
        _invalid(str(e))


def _location(name):
    row = frappe.db.get_value(LOCATION, _identifier(name), ['name', 'display_name', 'site_kind', 'rig', 'is_active'], as_dict=True)
    if not row or not row.is_active or (row.site_kind == 'Rig' and not row.rig) or row.site_kind not in ('Rig', 'Base'):
        _deny()
    return row


def _active_registry(name, kind):
    if not frappe.db.exists(REGISTRY, {'name': _identifier(name), 'kind': kind, 'active': 1}):
        _invalid('Select an active registry entry.')
    return name


def _echo_or_insert(doctype, row, same):
    # Database-enforced unique keys handle concurrent duplicate attempts. A retry may see only its own matching action.
    old = frappe.db.get_value(doctype, {'request_key': row['request_key']}, ['name', *same], as_dict=True)
    if old:
        if any(str(old.get(f) or '') != str(row.get(f) or '') for f in same):
            _invalid('This request ID already belongs to a different record.')
        return old.name
    return frappe.get_doc({'doctype': doctype, **row}).insert(ignore_permissions=True).name


def _read_transport(grants):
    return bool({'Truck Pusher', 'Leadership'} & roles_at(grants, None))


@frappe.whitelist(methods=['GET'])
def workspace():
    grants = _grants()
    locations = frappe.get_all(LOCATION, filters={'is_active': 1}, fields=['name', 'display_name', 'site_kind', 'rig'], order_by='display_name asc', limit_page_length=0)
    active_rigs = {row.rig for row in locations if row.site_kind == 'Rig' and row.rig}
    raw_slots = frappe.conf.get('rig_preview_slots')
    approved_slots = {}
    if isinstance(raw_slots, dict):
        values = [(k, v) for k, v in raw_slots.items() if k in {str(i) for i in range(1, 13)}
                  and isinstance(v, str) and v in active_rigs]
        approved_slots = {v: k for k, v in values if sum(other == v for _slot, other in values) == 1}
    visible = []
    for loc in locations:
        if loc.site_kind == 'Rig' and not loc.rig:
            continue
        reads, writes = entry_options(grants, loc.name, loc.site_kind == 'Rig')
        roles = roles_at(grants, loc.name)
        if reads or 'Storeman' in roles or 'Truck Pusher' in roles:
            points = ['Rig']
            if 'Drilling' in reads:
                points.append('Daily Report')
            if 'Safety' in reads:
                points.append('HSE Incident')
            if set(reads) & {'Mechanical', 'Electrical', 'Camp Repair'}:
                points.append('Repair Log')
            if 'Storeman' in roles:
                points.append('Spare Part')
            visible.append({'id': loc.name, 'label': loc.display_name, 'kind': loc.site_kind,
                            'slot': approved_slots.get(loc.rig) if loc.site_kind == 'Rig' else None,
                            'points': points, 'read': [x for x in reads if x != 'Attendance'],
                            'write': [x for x in writes if x != 'Attendance'], 'may_close_safety': 'Safety Manager' in roles,
                            'storeman': 'Storeman' in roles})
    return {'locations': visible, 'can_dispatch': 'Truck Pusher' in roles_at(grants, None),
            'can_read_transport': _read_transport(grants), 'documentation_only': True}


@frappe.whitelist(methods=['GET'])
def entries(location, kind):
    grants, loc = _grants(), _location(location)
    reads, _writes = entry_options(grants, loc.name, loc.site_kind == 'Rig')
    if kind not in reads:
        _deny()
    filters = {'location': loc.name, 'kind': kind}
    roles = roles_at(grants, loc.name)
    if kind == 'Drilling' and not roles & {'Tool Pusher', 'Night Pusher', 'Leadership'}:
        filters['recorded_by'] = frappe.session.user
    if kind in ('Mechanical', 'Electrical') and not roles & {'Mechanical Supervisor', 'Electrical Supervisor', 'Leadership'}:
        filters['recorded_by'] = frappe.session.user
    return frappe.get_all(ENTRY, filters=filters, fields=['name', 'activity_date', 'record_state', 'summary', 'amount', 'unit',
                           'duration_minutes', 'issues', 'details', 'closed_at', 'closure_note'],
                           order_by='activity_date desc, creation desc', limit_page_length=LIMIT)


@frappe.whitelist(methods=['POST'])
def record_entry(location, kind, request_key, activity_date, summary, details='', amount='', unit='', duration_minutes=None, issues=''):
    grants = _grants()
    _session_action()
    loc = _location(location)
    _reads, writes = entry_options(grants, loc.name, loc.site_kind == 'Rig')
    if kind not in writes:
        _deny()
    if kind == 'Attendance':
        _invalid('Attendance handoff remains disabled pending the approved field and payroll boundaries.')
    row = dict(request_key=_key(request_key), kind=kind, location=loc.name, recorded_by=frappe.session.user,
               recorded_at=now_datetime(), activity_date=_day(activity_date), record_state='Open' if kind == 'Safety' else 'Recorded',
               summary=_text(summary, 180), details=_text(details, optional=True))
    if kind == 'Drilling':
        try:
            minutes = int(duration_minutes)
        except (ValueError, TypeError):
            _invalid('Enter duration in whole minutes.')
        if isinstance(duration_minutes, bool) or str(minutes) != str(duration_minutes) or not 1 <= minutes <= 1440 or unit not in ('m', 'ft'):
            _invalid('Enter a valid duration and choose metres or feet.')
        try:
            drilling_amount = qtext(decimal_quantity(amount, zero=True))
        except ValueError as e:
            _invalid(str(e))
        row.update(amount=drilling_amount, unit=unit, duration_minutes=minutes, issues=_text(issues, optional=True))
    return {'name': _echo_or_insert(ENTRY, row, tuple(k for k in row if k != 'recorded_at' and k != 'record_state'))}


@frappe.whitelist(methods=['POST'])
def close_safety(name, reason):
    grants = _grants()
    _session_action()
    identity = _identifier(name)
    site = frappe.db.get_value(ENTRY, identity, 'location')
    if not site or 'Safety Manager' not in roles_at(grants, _location(site).name):
        _deny()
    row = frappe.get_doc(ENTRY, identity, for_update=True)
    if row.kind != 'Safety' or row.record_state != 'Open':
        _deny()
    row.update(dict(record_state='Closed', closed_by=frappe.session.user, closed_at=now_datetime(), closure_note=_text(reason)))
    row.save(ignore_permissions=True)
    return {'name': row.name, 'status': row.record_state}


@frappe.whitelist(methods=['GET'])
def dispatch_list(location=None):
    grants = _grants()
    fields = ['name', 'origin', 'destination', 'driver', 'truck', 'item', 'quantity', 'cargo', 'stage',
              'ordered_at', 'handed_over_at', 'received_at', 'received_quantity', 'used_quantity']
    if location:
        loc = _location(location)
        if not (_read_transport(grants) or 'Storeman' in roles_at(grants, loc.name)):
            _deny()
        rows = frappe.get_all(DISPATCH, or_filters=[['origin', '=', loc.name], ['destination', '=', loc.name]],
                              fields=fields, order_by='creation desc', limit_page_length=LIMIT)
    else:
        if not _read_transport(grants):
            _deny()
        rows = frappe.get_all(DISPATCH, fields=fields, order_by='creation desc', limit_page_length=LIMIT)
    for row in rows:
        if _read_transport(grants) or dispatch_visibility(grants, row.origin, row.destination):
            row['driver_label'] = frappe.db.get_value(REGISTRY, row.driver, 'display_name')
            row['truck_label'] = frappe.db.get_value(REGISTRY, row.truck, 'display_name')
            row['origin_label'] = frappe.db.get_value(LOCATION, row.origin, 'display_name')
            row['destination_label'] = frappe.db.get_value(LOCATION, row.destination, 'display_name')
    return [r for r in rows if _read_transport(grants) or dispatch_visibility(grants, r.origin, r.destination)]


@frappe.whitelist(methods=['GET'])
def transport_overview(month):
    grants = _grants()
    if 'Truck Pusher' not in roles_at(grants, None):
        _deny()
    if not isinstance(month, str) or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', month):
        _invalid('Enter a year and month.')
    start = getdate(month + '-01')
    from frappe.utils import add_months
    end = add_months(start, 1)
    # A received destination record counts once. No invented route/stop or payroll semantics, no monthly write-off.
    counts = {r.driver: r.total for r in frappe.db.sql('''select driver, count(*) as total from `tabRig Ops Dispatch`
        where received_at >= %s and received_at < %s and stage in ('Received', 'Receipt Difference')
        and CAST(received_quantity AS DECIMAL(15,3)) > 0 group by driver''', (start, end), as_dict=True)}
    drivers = frappe.get_all(REGISTRY, filters={'kind': 'Driver'}, fields=['name', 'display_name', 'active'], order_by='display_name asc', limit_page_length=0)
    trucks = frappe.get_all(REGISTRY, filters={'kind': 'Truck', 'active': 1}, fields=['name', 'display_name'], order_by='display_name asc', limit_page_length=0)
    for d in drivers:
        d['deliveries'] = counts.get(d.name, 0)
    return {'month': month, 'drivers': drivers, 'trucks': trucks, 'truck_count': len(trucks), 'period_closure': 'Not enabled'}


@frappe.whitelist(methods=['POST'])
def issue_dispatch(origin, destination, driver, truck, item, quantity, cargo, request_key):
    grants = _grants()
    _session_action()
    if 'Truck Pusher' not in roles_at(grants, None):
        _deny()
    src, dst = _location(origin), _location(destination)
    if src.name == dst.name:
        _invalid('Select two distinct locations.')
    item = _identifier(item)
    if not frappe.db.exists('Item', {'name': item, 'disabled': 0, 'is_stock_item': 1}):
        _invalid('Select an active stock item.')
    row = dict(request_key=_key(request_key), origin=src.name, destination=dst.name,
               driver=_active_registry(driver, 'Driver'), truck=_active_registry(truck, 'Truck'), item=item,
               quantity=_qty(quantity), cargo=_text(cargo), stage='Ordered', ordered_by=frappe.session.user, ordered_at=now_datetime())
    return {'name': _echo_or_insert(DISPATCH, row, tuple(k for k in row if k not in ('ordered_at', 'stage')))}


@frappe.whitelist(methods=['POST'])
def store_action(name, action, quantity=None, driver=None, truck=None, request_key=None, purpose=''):
    grants = _grants()
    _session_action()
    identity = _identifier(name)
    if action not in ('handover', 'receipt', 'use'):
        _deny()
    fields = ('origin', 'destination')
    addresses = frappe.db.get_value(DISPATCH, identity, fields, as_dict=True)
    if not addresses:
        _deny()
    required = addresses.origin if action == 'handover' else addresses.destination
    if 'Storeman' not in roles_at(grants, _location(required).name):
        _deny()
    row = frappe.get_doc(DISPATCH, identity, for_update=True)
    if action == 'handover':
        if row.driver != driver or row.truck != truck or row.quantity != _qty(quantity):
            _invalid('Driver, truck and actual dispatched quantity must match the instruction. Refer mismatches for review.')
    if action == 'use':
        item = dict(request_key=_key(request_key), dispatch=row.name, quantity=_qty(quantity), purpose=_text(purpose),
                    recorded_by=frappe.session.user, recorded_at=now_datetime())
        old = frappe.db.get_value(USE, {'request_key': item['request_key']}, ['dispatch', 'recorded_by', 'quantity', 'purpose'], as_dict=True)
        if old:
            if any(old.get(k) != item[k] for k in ('dispatch', 'recorded_by', 'quantity', 'purpose')):
                _invalid('This request ID already belongs to a different record.')
            return {'name': row.name, 'status': row.stage, 'repeated': True}
    try:
        stage, actual, used = transition(row.stage, action, row.quantity, row.received_quantity or '0', row.used_quantity or '0', quantity)
    except ValueError as e:
        _invalid(str(e))
    changes = {'stage': stage}
    if action == 'handover':
        changes.update(handed_over_by=frappe.session.user, handed_over_at=now_datetime())
    elif action == 'receipt':
        changes.update(received_by=frappe.session.user, received_at=now_datetime(), received_quantity=actual)
    else:
        _echo_or_insert(USE, item, ('dispatch', 'quantity', 'purpose', 'recorded_by'))
        changes['used_quantity'] = used
    row.update(changes)
    row.save(ignore_permissions=True)
    return {'name': row.name, 'status': row.stage}
