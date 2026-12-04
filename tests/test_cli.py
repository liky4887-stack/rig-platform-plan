import contextlib
import io
import os
import tempfile
import unittest

from rigplan import __main__ as cli


def run(*args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli.main(list(args))
    return rc, buf.getvalue()


class CliTests(unittest.TestCase):
    def test_breakeven_prints_f1_numbers(self):
        rc, out = run("breakeven")
        self.assertEqual(rc, 0)
        self.assertIn("69.4", out)
        self.assertIn("195.3", out)

    def test_asks_are_evaluated(self):
        rc, out = run("breakeven", "--asks", "120000", "120000")
        self.assertIn("verdict", out)

    def test_check_and_schedule_run(self):
        self.assertEqual(run("check")[0], 0)
        self.assertIn("R4", run("schedule")[1])

    def test_track_list_has_all_items(self):
        out = run("track", "list")[1]
        self.assertIn("D1 ", out)
        self.assertIn("C1 ", out)

    def test_set_unknown_id_fails_and_known_is_recorded(self):
        old = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            os.chdir(d)
            try:
                with self.assertRaises(KeyError):
                    run("track", "set", "ZZ9", "Done")
                self.assertIn("recorded", run("track", "set", "D1", "Done")[1])
                self.assertTrue(os.path.exists(".rigplan-state.json"))
            finally:
                os.chdir(old)

    def test_report_has_sections_and_no_emdash(self):
        out = run("report", "--lang", "en")[1]
        for h in ("## Cost", "## Checks", "## Items", "## Findings", "## Gaps"):
            self.assertIn(h, out)
        self.assertNotIn("\u2014", out)


if __name__ == "__main__":
    unittest.main()


class TraceDocTests(unittest.TestCase):
    def test_traceability_doc_is_current(self):
        from pathlib import Path
        from rigplan import trace_doc
        self.assertEqual((Path(trace_doc.ROOT) / "docs" / "TRACEABILITY.md").read_text(encoding="utf-8"), trace_doc.render())


class ArabicReport(unittest.TestCase):
    def test_default_report_is_arabic_rtl_with_source_lines(self):
        out = run("report")[1]
        self.assertIn('dir="rtl"', out)
        self.assertIn("## التكلفة", out)
        self.assertIn("69.4", out)
        self.assertNotIn("\u2014", out)


class AnalysesCli(unittest.TestCase):
    def test_arabic_default_and_numbers(self):
        out = run("analyses")[1]
        self.assertIn("## التحليلات".replace("## ", ""), out)
        self.assertIn("69.4", out)
        self.assertIn("May 2030", out)

    def test_english(self):
        self.assertIn("## Owner ask sensitivity", run("analyses", "--lang", "en")[1])


class CiFiles(unittest.TestCase):
    def test_demo_seed_refuses_without_allow_tests(self):
        from pathlib import Path
        src = Path("apps/rig_platform/rig_platform/setup/demo.py").read_text(encoding="utf-8")
        self.assertIn('frappe.conf.get("allow_tests")', src)
        self.assertLess(src.index("allow_tests"), src.index("insert("))

    def test_workflow_uploads_screenshots_and_least_privilege(self):
        from pathlib import Path
        y = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertIn("upload-artifact", y)
        self.assertIn("contents: read", y)


class UserHelperOrder(unittest.TestCase):
    def test_make_user_returns_email_and_adds_roles_after_insert(self):
        from pathlib import Path
        src = Path("apps/rig_platform/rig_platform/rig_platform/doctype/rig/test_roles.py").read_text(encoding="utf-8")
        body = src[src.index("def make_user"):src.index("class TestRoles")]
        self.assertLess(body.index(".insert("), body.index(".add_roles("))
        self.assertIn("return email", body)
        demo = Path("apps/rig_platform/rig_platform/setup/demo.py").read_text(encoding="utf-8")
        self.assertLess(demo.index("u.insert("), demo.index("u.add_roles("))
