import unittest

from rig_platform.logic import csv_import as c
from rig_platform.logic import health as h


class CsvTests(unittest.TestCase):
    def test_good_file(self):
        r = c.parse("Rate Tier", "tier_name,rate\nDay rate,100\nStandby,50.5\n")
        self.assertEqual((r["errors"], r["rows"]), ([], [{"tier_name": "Day rate", "rate": 100.0}, {"tier_name": "Standby", "rate": 50.5}]))

    def test_header_problems(self):
        r = c.parse("Rate Tier", "rate\n5\n")
        self.assertEqual(r["errors"][0], {"line": 1, "code": "missing_column", "field": "tier_name"})
        r = c.parse("Rate Tier", "tier_name,colour\nA,red\n")
        self.assertEqual(r["errors"][0]["code"], "unknown_column")

    def test_row_errors_carry_line_and_field(self):
        r = c.parse("Crew Certificate", "person_name,certificate_kind,expiry_date\nA,Medical,2027-13-01\n,RigPass,2027-01-01\nC,Nope,2027-01-01\n")
        self.assertEqual([(e["line"], e["code"], e["field"]) for e in r["errors"]], [(2, "bad_date", "expiry_date"), (3, "required", "person_name"), (4, "bad_option", "certificate_kind")])

    def test_duplicates_in_file_and_empty_and_bom(self):
        r = c.parse("Code Class", "\ufeffcode,activity_class\n2,Productive\n2,Down\n")
        self.assertEqual(r["errors"], [{"line": 3, "code": "dup_in_file", "field": "code"}])
        self.assertEqual(c.parse("Rig", "")["errors"][0]["code"], "empty")

    def test_int_and_check(self):
        self.assertEqual(c.parse("Code Class", "code,activity_class\nx,Down\n")["errors"][0]["code"], "bad_number")
        r = c.parse("Rig", "rig_name,current_status,is_pilot_rig\nR1,Idle,yes\nR2,Idle,0\n")
        self.assertEqual([x["is_pilot_rig"] for x in r["rows"]], [1, 0])

    def test_row_limit(self):
        big = "tier_name\n" + "\n".join(f"t{i}" for i in range(c.MAX_ROWS + 1))
        self.assertEqual(c.parse("Rate Tier", big)["errors"][0]["code"], "too_many_rows")


class HealthTests(unittest.TestCase):
    BASE = {"scheduler_inactive": False, "daily_age_h": 10, "weekly_age_h": 50, "backup_age_h": 12, "rigs": 12, "expected_rigs": 12, "errors_24h": 0, "code_classes": 3, "tiers_total": 2, "tiers_without_rate": 0}

    def st(self, **kw):
        return {x["code"]: x["status"] for x in h.evaluate({**self.BASE, **kw})}

    def test_all_ok(self):
        self.assertEqual(set(self.st().values()), {"ok"})

    def test_stale_and_unknown(self):
        s = self.st(daily_age_h=80, weekly_age_h=300, backup_age_h=None, scheduler_inactive=True)
        self.assertEqual((s["daily_rollup"], s["weekly_rollup"], s["backup"], s["scheduler"]), ("bad", "warn", "unknown", "bad"))

    def test_never_ran_is_warn_not_ok(self):
        self.assertEqual(self.st(daily_age_h=None)["daily_rollup"], "warn")

    def test_worst_first(self):
        self.assertEqual(h.evaluate({**self.BASE, "scheduler_inactive": True})[0]["code"], "scheduler")


class HomeTests(unittest.TestCase):
    def test_home_by_role(self):
        from rig_platform.logic import permissions as p
        self.assertEqual(p.home_page(["Rig Company Man"]), "tablet")
        self.assertEqual(p.home_page(["Rig Approver", "Rig Viewer"]), "decisions")
        self.assertEqual(p.home_page(["Rig Viewer"]), "overview")
        self.assertEqual(p.home_page(["System Manager", "Rig Company Man"]), "overview")
        self.assertEqual(p.home_page([]), "overview")
