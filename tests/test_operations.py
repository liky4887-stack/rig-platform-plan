import unittest
from pathlib import Path
import json
from rig_platform.logic.operations import Grant, entry_options, dispatch_visibility, decimal_quantity, transition


class Scope(unittest.TestCase):
    def test_specialty_and_rig(self):
        g = (Grant('Mechanic', 'r6'),)
        self.assertEqual(entry_options(g, 'r6', True), (['Mechanical'], ['Mechanical']))
        self.assertEqual(entry_options(g, 'r9', True), ([], []))
        self.assertEqual(entry_options(g, 'r6', False), ([], []))
        for r in ('r6', 'r9'):
            self.assertEqual(entry_options([Grant('Electrical Supervisor')], r, True), (['Electrical'], []))

    def test_only_specified_mobile_assignments(self):
        g = (Grant('Camp Maintenance', 'r6'), Grant('Camp Maintenance', 'r9'))
        self.assertEqual(entry_options(g, 'r9', True), (['Camp Repair'], ['Camp Repair']))
        self.assertEqual(entry_options(g, 'r2', True), ([], []))
        self.assertEqual(entry_options([Grant('Camp Maintenance')], 'r2', True), ([], []))

    def test_leadership_does_not_get_attendance_or_mutation(self):
        seen, write = entry_options([Grant('Leadership')], 'r2', True)
        self.assertIn('Safety', seen)
        self.assertNotIn('Attendance', seen)
        self.assertEqual(write, [])
        self.assertEqual(entry_options([Grant('Driller', 'r9')], 'r9', True), (['Drilling'], ['Drilling']))
        self.assertEqual(entry_options([Grant('Tool Pusher', 'r9')], 'r9', True), (['Drilling', 'Attendance'], ['Attendance']))

    def test_transport_record_scope(self):
        self.assertTrue(dispatch_visibility([Grant('Truck Pusher')], 'base', 'r6'))
        self.assertTrue(dispatch_visibility([Grant('Storeman', 'r6')], 'base', 'r6'))
        self.assertTrue(dispatch_visibility([Grant('Storeman', 'base')], 'base', 'r6'))
        for grant in (Grant('Transport Staff'), Grant('Storeman', 'r2'), Grant('Driller', 'r6')):
            self.assertFalse(dispatch_visibility([grant], 'base', 'r6'))

    def test_doc_types_are_admin_only_without_native_operational_mutations(self):
        p=Path(__file__).resolve().parents[1]/'apps/rig_platform/rig_platform/rig_operations/doctype'
        for f in p.glob('*/*.json'):
            doc=json.loads(f.read_text())
            self.assertEqual([v['role'] for v in doc['permissions']], ['System Manager'])
            if doc['name'] in ('Rig Ops Entry', 'Rig Ops Dispatch', 'Rig Ops Use'):
                self.assertEqual(doc['permissions'], [{'role':'System Manager','read':1}])
                self.assertTrue(any(x.get('unique')==1 and x['fieldname']=='request_key' for x in doc['fields']))


class Transport(unittest.TestCase):
    def test_received_first_with_partial(self):
        self.assertEqual(transition('Ordered','handover','10'), ('In Transit','0','0'))
        self.assertEqual(transition('In Transit','receipt','10',value='8.375'), ('Receipt Difference','8.375','0'))
        self.assertEqual(transition('Receipt Difference','use','10','8.375','0',value='0.375'), ('Receipt Difference','8.375','0.375'))
        self.assertEqual(transition('Received','use','10','10','7',value='3'), ('Received','10','10'))

    def test_wrong_order_or_quantities(self):
        for args in [('Ordered','receipt','10','0','0','10'),('In Transit','receipt','10','0','0','10.001'),
                     ('In Transit','use','10','10','0','1'),('Received','use','10','10','9','1.001')]:
            with self.assertRaises(ValueError): transition(*args)
        for invalid in (1, 'NaN', 'Infinity', '-1', '0', '0.0001', '999999999999'):
            with self.assertRaises(ValueError): decimal_quantity(invalid)
