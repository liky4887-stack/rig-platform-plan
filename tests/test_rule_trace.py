import unittest

from rig_platform.logic.rules import RULES
from rigplan.source import Source


class RuleTrace(unittest.TestCase):
    def test_every_rule_is_on_its_line(self):
        src = Source.load()
        for name, (line, text) in RULES.items():
            with self.subTest(rule=name):
                self.assertIn(text, src.line(line), f"rule {name}: line {line} does not say it")


if __name__ == "__main__":
    unittest.main()
