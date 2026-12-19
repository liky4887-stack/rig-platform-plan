"""Native ERPNext tests; nothing here uses real drivers, stock, or company data."""
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate
from rig_platform import operations_api as ops


class TestOperationsPilot(IntegrationTestCase):
    def setUp(self):
        frappe.set_user('Administrator')
        self.saved_gate = frappe.conf.get('rig_operations_pilot')
        self.saved_slots = frappe.conf.get('rig_preview_slots')
        self.addCleanup(self.reset_site)
        frappe.conf['rig_operations_pilot'] = True
        suffix = uuid4().hex[:8]
        self.suffix = suffix
        self.base = self.doc(ops.LOCATION, display_name='QA Base ' + suffix, site_kind='Base', is_active=1).name
        self.r6 = self.rig('QA Rig 6 ' + suffix)
        self.r9 = self.rig('QA Rig 9 ' + suffix)
        frappe.conf['rig_preview_slots'] = {'6':frappe.db.get_value(ops.LOCATION,self.r6,'rig'),
                                            '9':frappe.db.get_value(ops.LOCATION,self.r9,'rig')}

    def reset_site(self):
        frappe.set_user('Administrator')
        frappe.conf['rig_operations_pilot'] = self.saved_gate
        frappe.conf['rig_preview_slots'] = self.saved_slots

    def doc(self, doctype, **values):
        return frappe.get_doc({'doctype': doctype, **values}).insert(ignore_permissions=True)

    def rig(self, label):
        rig = self.doc('Rig', rig_name=label, current_status='Idle')
        return self.doc(ops.LOCATION, display_name=label, site_kind='Rig', rig=rig.name, is_active=1).name

    def user(self, job, loc=None):
        email = f'{uuid4().hex[:12]}@test.example.com'
        u = self.doc('User', email=email, first_name='QA', send_welcome_email=0, enabled=1)
        self.doc(ops.GRANT, account=u.name, job=job, location=loc, active=1)
        return u.name

    def test_driller_source_fields_and_safety_manager_owns_closure(self):
        driller = self.user('Driller', self.r6)
        officer = self.user('Safety Officer', self.r6)
        manager = self.user('Safety Manager')
        supervisor = self.user('Tool Pusher', self.r6)
        frappe.set_user(driller)
        self.assertFalse(frappe.has_permission(ops.ENTRY, 'create'))
        locations = ops.workspace()['locations']
        self.assertEqual([(x['id'], x['slot'], x['points']) for x in locations], [(self.r6,'6',['Rig','Daily Report'])])
        args = dict(kind='Drilling', request_key=str(uuid4()), activity_date=nowdate(), summary='QA Shift', amount='38.250', unit='m', duration_minutes=90, issues='QA obstacle')
        with self.assertRaises(frappe.PermissionError):
            ops.record_entry(self.r9, **args)
        first = ops.record_entry(self.r6, **args)
        self.assertEqual(ops.record_entry(self.r6, **args), first)
        self.assertEqual(ops.entries(self.r6, 'Drilling')[0].duration_minutes, 90)
        frappe.set_user(supervisor)
        self.assertEqual(ops.entries(self.r6, 'Drilling')[0].amount, '38.250')
        with self.assertRaises(frappe.ValidationError):
            ops.record_entry(self.r6, 'Attendance', request_key=str(uuid4()), activity_date=nowdate(), summary='QA Attendance')
        frappe.set_user(officer)
        case = ops.record_entry(self.r6, 'Safety', str(uuid4()), nowdate(), 'QA Observation')['name']
        with self.assertRaises(frappe.PermissionError):
            ops.close_safety(case, 'QA closure')
        frappe.set_user(manager)
        self.assertTrue(all(x['points']==['Rig','HSE Incident'] for x in ops.workspace()['locations']))
        self.assertEqual(ops.close_safety(case, 'QA verified')['status'], 'Closed')
        with self.assertRaises(frappe.PermissionError):
            ops.close_safety(case, 'QA duplicate')
        self.assertEqual(ops.entries(self.r6, 'Safety')[0].closure_note, 'QA verified')
        with self.assertRaises(frappe.PermissionError):
            ops.entries(self.r6, 'Drilling')

    def test_cross_rig_stock_documentation_and_monthly_count(self):
        routing = self.user('Truck Pusher')
        src, dst = self.user('Storeman', self.base), self.user('Storeman', self.r6)
        outsider = self.user('Storeman', self.r9)
        d = self.doc(ops.REGISTRY, display_name='QA Driver', kind='Driver', active=1).name
        t = self.doc(ops.REGISTRY, display_name='QA Truck', kind='Truck', active=1).name
        group = frappe.db.get_value('Item Group', {'is_group': 0}, 'name') or self.doc('Item Group', item_group_name='QA Material ' + self.suffix, is_group=0).name
        uom = frappe.db.get_value('UOM', {'enabled': 1}, 'name') or self.doc('UOM', uom_name='QA UOM ' + self.suffix, enabled=1).name
        item = self.doc('Item', item_code='QA-Part-' + self.suffix, item_group=group, stock_uom=uom, is_stock_item=1).name
        counts = [frappe.db.count(q) for q in ('Stock Entry', 'Stock Ledger Entry', 'GL Entry')]
        frappe.set_user(routing)
        args = (self.base, self.r6, d, t, item, '10', 'QA cargo', str(uuid4()))
        order = ops.issue_dispatch(*args)['name']
        self.assertEqual(ops.issue_dispatch(*args)['name'], order)
        month = nowdate()[:7]
        get_count = lambda: next(r.deliveries for r in ops.transport_overview(month)['drivers'] if r.name == d)
        self.assertEqual(get_count(), 0)
        with self.assertRaises(frappe.PermissionError):
            ops.store_action(order, 'handover', '10', d, t)
        frappe.set_user(dst)
        with self.assertRaises(frappe.PermissionError):
            ops.store_action(order, 'handover', '10', d, t)
        with self.assertRaises(frappe.ValidationError):
            ops.store_action(order, 'receipt', '8')
        frappe.set_user(src)
        with self.assertRaises(frappe.ValidationError):
            ops.store_action(order, 'handover', '9', d, t)
        self.assertEqual(ops.store_action(order, 'handover', '10', d, t)['status'], 'In Transit')
        with self.assertRaises(frappe.PermissionError):
            ops.store_action(order, 'receipt', '8')
        frappe.set_user(outsider)
        self.assertEqual(ops.dispatch_list(self.r9), [])
        with self.assertRaises(frappe.PermissionError):
            ops.dispatch_list(self.r6)
        with self.assertRaises(frappe.PermissionError):
            ops.store_action(order, 'receipt', '8')
        frappe.set_user(dst)
        self.assertEqual(ops.store_action(order, 'receipt', '8')['status'], 'Receipt Difference')
        key = str(uuid4())
        ops.store_action(order, 'use', '2', request_key=key, purpose='QA consumption')
        self.assertTrue(ops.store_action(order, 'use', '2', request_key=key, purpose='QA consumption')['repeated'])
        with self.assertRaises(frappe.ValidationError):
            ops.store_action(order, 'use', '6.001', request_key=str(uuid4()), purpose='QA overconsumption')
        frappe.set_user(routing)
        self.assertEqual(get_count(), 1)
        self.assertEqual([frappe.db.count(q) for q in ('Stock Entry', 'Stock Ledger Entry', 'GL Entry')], counts)

    def test_fail_closed_on_non_granted_or_bad_site_config(self):
        persona = self.user('Electrician', self.r6)
        self.doc(ops.GRANT, account=persona, job='Electrician', location=self.r9, active=1)
        frappe.set_user(persona)
        with self.assertRaises(frappe.PermissionError):
            ops.workspace()
        frappe.set_user('Guest')
        with self.assertRaises(frappe.PermissionError):
            ops.workspace()
        frappe.conf['rig_operations_pilot'] = 'true'
        frappe.set_user(persona)
        with self.assertRaises(frappe.PermissionError):
            ops.workspace()
