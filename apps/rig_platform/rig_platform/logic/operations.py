"""The private operations pilot: explicit scope, decimal quantities, no ERP ledger writes."""
from decimal import Decimal, InvalidOperation
from dataclasses import dataclass
from typing import Optional

CATEGORIES = {
    'Drilling': ({'Driller'}, {'Driller', 'Tool Pusher', 'Night Pusher'}),
    'Safety': ({'Safety Officer'}, {'Safety Officer', 'Safety Manager'}),
    'Camp': ({'Camp Supervisor'}, {'Camp Supervisor', 'Camp Manager'}),
    'Camp Repair': ({'Camp Maintenance'}, {'Camp Maintenance', 'Camp Manager'}),
    'Mechanical': ({'Mechanic'}, {'Mechanic', 'Mechanical Supervisor'}),
    'Electrical': ({'Electrician'}, {'Electrician', 'Electrical Supervisor'}),
    'Attendance': ({'Tool Pusher', 'Night Pusher'}, {'Tool Pusher', 'Night Pusher'}),
}
FLEET = {'Leadership', 'Truck Pusher', 'Safety Manager', 'Camp Manager',
         'Mechanical Supervisor', 'Electrical Supervisor'}
JOBS = FLEET | {'Transport Staff'} | {j for rw in CATEGORIES.values() for roles in rw for j in roles} | {'Storeman'}
RIG_ONLY = {'Mechanic', 'Electrician', 'Driller', 'Tool Pusher', 'Night Pusher', 'Safety Officer'}


@dataclass(frozen=True)
class Grant:
    job: str
    location: Optional[str] = None

    def at(self, location):
        return bool(self.location and self.location == location) or (self.location is None and self.job in FLEET)


def roles_at(grants, location):
    return {g.job for g in grants if g.job in JOBS and g.at(location)}


def entry_options(grants, location, is_rig):
    roles = roles_at(grants, location)
    if not is_rig:
        roles -= RIG_ONLY | {'Mechanical Supervisor', 'Electrical Supervisor'}
    visible, writable = [], []
    for kind, (writers, readers) in CATEGORIES.items():
        if not is_rig and kind in ('Drilling', 'Attendance', 'Mechanical', 'Electrical'):
            continue
        if roles & readers or ('Leadership' in roles and kind != 'Attendance'):
            visible.append(kind)
        if roles & writers:
            writable.append(kind)
    return visible, writable


def dispatch_visibility(grants, origin, destination):
    return ('Truck Pusher' in roles_at(grants, None)
            or 'Leadership' in roles_at(grants, None)
            or 'Storeman' in (roles_at(grants, origin) | roles_at(grants, destination)))


def decimal_quantity(v, zero=False):
    # Use text instead of Float storage to retain scale and exact receipt/use arithmetic.
    if not isinstance(v, str) or len(v) > 22:
        raise ValueError('Enter a decimal as text.')
    try:
        n = Decimal(v)
    except (ValueError, InvalidOperation) as exc:
        raise ValueError('Invalid decimal quantity.') from exc
    if not n.is_finite() or n < 0 or (not zero and n == 0) or n > 100000000 or n.as_tuple().exponent < -3:
        raise ValueError('Quantity must fit the allowed range and three decimal places.')
    return n


def qtext(n):
    return format(n, 'f')


TRANSITIONS = {'handover': 'Ordered', 'receipt': 'In Transit', 'use': ('Received', 'Receipt Difference')}


def transition(stage, action, assigned, received='0', used='0', value=None):
    expected = TRANSITIONS.get(action)
    if not expected or (stage not in expected if isinstance(expected, tuple) else stage != expected):
        raise ValueError('Action is not available in this state.')
    if action == 'handover':
        return 'In Transit', received, used
    if action == 'receipt':
        total, actual = decimal_quantity(assigned), decimal_quantity(value, zero=True)
        if actual > total:
            raise ValueError('Receipt cannot exceed the ordered quantity.')
        return ('Received' if actual == total else 'Receipt Difference'), qtext(actual), used
    balance = decimal_quantity(received, zero=True)
    new_used = decimal_quantity(used, zero=True) + decimal_quantity(value)
    if new_used > balance:
        raise ValueError('Usage cannot exceed the quantity actually received.')
    return stage, received, qtext(new_used)
