import ast
import re
import unittest
from pathlib import Path

from rig_platform.logic import daily_report as dr
from rig_platform.logic import messages as m

LOGIC = Path(__file__).resolve().parent.parent / "apps/rig_platform/rig_platform/logic"
AR = re.compile(r"[\u0600-\u06FF]")


def raised_samples():
    """Every message a rule file raises, f-string holes filled with a sample value."""
    out = []
    for p in LOGIC.glob("*.py"):
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and node.exc.args:
                a = node.exc.args[0]
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    out.append((p.name, a.value))
                elif isinstance(a, ast.JoinedStr):
                    text = "".join(v.value if isinstance(v, ast.Constant) else "7" for v in a.values)
                    out.append((p.name, text))
    return out


class MessageTests(unittest.TestCase):
    def test_every_raised_rule_message_has_arabic(self):
        samples = raised_samples()
        self.assertGreater(len(samples), 15)
        for fname, text in samples:
            self.assertRegex(m.translate(text, "ar"), AR, f"{fname}: {text}")

    def test_checker_messages_have_arabic(self):
        import datetime as dt
        D = dt.datetime
        acts = [dr.Activity(D(2027, 1, 1, 0), D(2027, 1, 1, 7), 2), dr.Activity(D(2027, 1, 1, 6), D(2027, 1, 1, 13), 40), dr.Activity(D(2027, 1, 1, 8), D(2027, 1, 1, 8), 2)]
        msgs = dr.check_time_log(acts, D(2027, 1, 1, 0), D(2027, 1, 1, 12)) + dr.check_time_log([], D(2027, 1, 2), D(2027, 1, 1)) + dr.check_crew([{"name": "", "hours": 30}])
        self.assertGreaterEqual(len(msgs), 6)
        for x in msgs:
            self.assertRegex(m.translate(x, "ar"), AR, x)

    def test_english_is_unchanged_and_joined_lines_translate_each(self):
        self.assertEqual(m.translate("no approver", "en"), "no approver")
        both = m.translate("no approver<br>The requester cannot be changed", "ar")
        self.assertEqual(both.count("<br>"), 1)
        self.assertEqual(len(AR.findall(both.split("<br>")[1])) > 0, True)

    def test_values_are_kept(self):
        self.assertIn("12", m.translate("fingerprint must be at least 12 characters, got 8", "ar"))
        self.assertIn("8", m.translate("fingerprint must be at least 12 characters, got 8", "ar"))

    def test_no_emdash(self):
        self.assertNotIn("\u2014", Path(m.__file__).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()


class ApiMessages(unittest.TestCase):
    def test_client_id_message(self):
        self.assertRegex(m.translate("client_id is required", "ar"), AR)
