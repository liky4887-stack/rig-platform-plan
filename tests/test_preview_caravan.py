"""The site-handshake routes and explicit slot mapping do not weaken authorization."""
import ast
import re
from collections import Counter
from pathlib import Path
import unittest

BASE = Path(__file__).resolve().parents[1] / 'compat' / 'rig_preview'


class CaravanPreviewTests(unittest.TestCase):
    def test_slot_policy_filters_unpermitted_duplicate_and_unknown_ids(self):
        tree = ast.parse((BASE / 'animated_rigs.py').read_text())
        target = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_approved_slots')
        globals_ = {'Counter': Counter}
        exec(compile(ast.Module(body=[target], type_ignores=[]), '<slot-policy>', 'exec'), globals_)
        slots = globals_['_approved_slots']
        rows = [{'name': 'R1'}, {'name': 'R2'}]
        self.assertEqual(slots(None, rows), {})
        self.assertEqual(slots({'1': 'R2', '2': 'R1', '3': 'R2', '4': 'hidden', '13': 'R1', '5': []}, rows), {'2': 'R1'})
        self.assertEqual(slots({'1': 'R1'}, []), {})

    def test_only_one_guest_media_endpoint(self):
        def guest_apis(file):
            return [n.name for n in ast.parse(file.read_text()).body
                    if isinstance(n, ast.FunctionDef) and any('allow_guest=True' in ast.unparse(d) for d in n.decorator_list)]
        self.assertEqual(guest_apis(BASE / 'animated_rigs.py'), [])
        self.assertEqual(guest_apis(BASE / 'preview_glass.py'), ['caravan_still'])

    def test_rig_scene_images_are_exactly_allowlisted_and_uses_the_same_guard(self):
        tree = ast.parse((BASE / 'animated_rigs.py').read_text())
        rule = next(n.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'MEDIA_NAME')
        regex = re.compile(ast.literal_eval(rule.args[0]))
        self.assertIsNotNone(regex.fullmatch('single-rig.webp'))
        self.assertIsNotNone(regex.fullmatch('rig-landscape.webp'))
        self.assertIsNotNone(regex.fullmatch('rig-portrait.webp'))
        self.assertIsNone(regex.fullmatch('rig-landscape.png'))
        for name in ('single-rig.png', 'single-rig-2.webp', 'private/single-rig.webp'):
            self.assertIsNone(regex.fullmatch(name))
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'frame')
        self.assertEqual(ast.unparse(fn.body[0]), '_guard()')

    def test_diagram_never_grants_posting_signing_or_arbitrary_fields(self):
        tree = ast.parse((BASE / 'diagram_entries.py').read_text())
        node = next(n for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == 'WRITE')
        write = ast.literal_eval(node.value)
        self.assertNotIn('Rig Maintenance Order', write)
        self.assertNotIn('Rig Maintenance Reversal', write)
        self.assertNotIn('Copilot Proposal', write)
        self.assertNotIn('signed_by', write['Daily Report'])
        self.assertNotIn('on_hand', write['Spare Part'])
        self.assertIn('activities', write['Daily Report'])
        self.assertIn('crew', write['Daily Report'])
