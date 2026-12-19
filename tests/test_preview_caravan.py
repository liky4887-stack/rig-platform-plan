"""The site-handshake routes and explicit slot mapping do not weaken authorization."""
import ast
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
