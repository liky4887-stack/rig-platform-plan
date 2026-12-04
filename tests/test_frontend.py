import shutil
import subprocess
import unittest
from pathlib import Path

from rigplan import frontend_data

ROOT = Path(__file__).resolve().parent.parent


class FrontendTests(unittest.TestCase):
    def test_schedule_json_is_current(self):
        self.assertEqual(frontend_data.OUT.read_text(encoding="utf-8"), frontend_data.render())

    def test_items_json_is_current(self):
        self.assertEqual(frontend_data.ITEMS_OUT.read_text(encoding="utf-8"), frontend_data.render_items())

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_node_suite(self):
        r = subprocess.run(["node", "--test", str(ROOT / "tests" / "js" / "model.test.js"), str(ROOT / "tests" / "js" / "offline.test.js"), str(ROOT / "tests" / "js" / "photos.test.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_page_is_rtl_arabic_first_and_loads_scripts_in_order(self):
        html = (ROOT / "apps/rig_platform/rig_platform/www/rig-platform.html").read_text(encoding="utf-8")
        self.assertIn('lang="ar" dir="rtl"', html)
        self.assertLess(html.index("i18n.js"), html.index("model.js"))
        self.assertLess(html.index("model.js"), html.index("app.js"))

    def test_app_js_never_uses_innerhtml(self):
        js = (ROOT / "apps/rig_platform/rig_platform/public/js/app.js").read_text(encoding="utf-8")
        self.assertNotIn("innerHTML", js)

    def test_css_uses_logical_direction(self):
        css = (ROOT / "apps/rig_platform/rig_platform/public/css/rig.css").read_text(encoding="utf-8")
        for bad in ("margin-left", "margin-right", "padding-left", "padding-right", "border-left", "border-right", "text-align:left"):
            self.assertNotIn(bad, css)


if __name__ == "__main__":
    unittest.main()


class GanttLabels(unittest.TestCase):
    def test_bars_carry_no_text_and_rows_have_a_label_column(self):
        js = (ROOT / "apps/rig_platform/rig_platform/public/js/app.js").read_text(encoding="utf-8")
        css = (ROOT / "apps/rig_platform/rig_platform/public/css/rig.css").read_text(encoding="utf-8")
        self.assertIn('class: "glabel"', js)
        self.assertNotIn("text-overflow:ellipsis", css.split(".gbar")[1].split("}")[0])
        self.assertIn(".glabel", css)


class I18nDuplicateKeys(unittest.TestCase):
    def test_no_duplicate_key_inside_a_language_block(self):
        import re
        js = (ROOT / "apps/rig_platform/rig_platform/public/js/i18n.js").read_text(encoding="utf-8")
        blocks = re.split(r"\n    (?:ar|en): \{", js)[1:]
        self.assertEqual(len(blocks), 2)
        for b in blocks:
            body = b.split("\n    },")[0]
            keys = re.findall(r'"([\w.]+)":', body)
            dup = sorted({k for k in keys if keys.count(k) > 1})
            self.assertEqual(dup, [])


class NoDeadNav(unittest.TestCase):
    def test_every_nav_item_is_enabled_and_every_page_has_a_renderer(self):
        import re
        js = (ROOT / "apps/rig_platform/rig_platform/public/js/app.js").read_text(encoding="utf-8")
        pages = re.search(r"var PAGES = \[(.*?)\];", js, re.S).group(1)
        self.assertNotIn("false", pages)
        self.assertNotIn('"ready"', pages)
        for name in re.findall(r'\["(\w+)", true\]', pages):
            self.assertIn(name + ": page", js, name)
