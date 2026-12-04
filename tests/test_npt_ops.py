import datetime as dt
import unittest

from rig_platform.logic import npt, ops, rollup


class NptTests(unittest.TestCase):
    ACTS = [{"rig": "A", "code": 2, "hours": 6}, {"rig": "A", "code": 3, "hours": 2}, {"rig": "A", "code": 4, "hours": 2}, {"rig": "B", "code": 99, "hours": 5}, {"rig": "B", "code": 2, "hours": 5}]
    MAP = {2: "Productive", 3: "Standby", 4: "Down"}

    def test_per_rig_and_fleet(self):
        s = npt.summarize(self.ACTS, self.MAP)
        a = s["rigs"]["A"]
        self.assertEqual((a["utilisation_pct"], a["npt_pct"], a["logged_hours"], a["complete"]), (60.0, 40.0, 10.0, True))
        b = s["rigs"]["B"]
        self.assertEqual((b["unmapped"], b["utilisation_pct"], b["complete"]), (5.0, 100.0, False))
        self.assertEqual(s["fleet"]["logged_hours"], 20.0)

    def test_no_mapping_means_not_computed(self):
        s = npt.summarize(self.ACTS, {})
        self.assertIsNone(s["fleet"]["utilisation_pct"])
        self.assertIsNone(s["fleet"]["npt_pct"])
        self.assertEqual(s["fleet"]["unmapped"], 20.0)

    def test_empty(self):
        self.assertFalse(npt.summarize([], {})["fleet"]["complete"])


class OpsTests(unittest.TestCase):
    def test_spares(self):
        r = ops.spare_status([{"on_hand": 2, "reorder_level": 2, "unit_cost": 10}, {"on_hand": 5, "reorder_level": 0, "unit_cost": 0}, {"on_hand": 1, "reorder_level": 3}])
        self.assertEqual([x["low"] for x in r], [True, False, True])
        self.assertEqual([x["value"] for x in r], [20.0, None, None])

    def test_maintenance_by_hours(self):
        r = ops.maintenance_status([{"interval_hours": 100, "hours_since": 100}, {"interval_hours": 100, "hours_since": 90}, {"interval_hours": 100, "hours_since": 10}, {"interval_hours": 0, "hours_since": 5}])
        self.assertEqual([x["status"] for x in r], ["due", "soon", "ok", "unknown"])

    def test_certs(self):
        today = dt.date(2027, 5, 1)
        r = ops.cert_status([{"expiry_date": "2027-06-15"}, {"expiry_date": "2027-04-30"}, {"expiry_date": "2027-05-31"}], today)
        self.assertEqual([(x["status"], x["days_left"]) for x in r], [("expired", -1), ("expiring", 30), ("valid", 45)])

    def test_rollup_alerts_for_ops(self):
        today = dt.date(2027, 5, 3)
        s = rollup.build("Daily", today, [], [], [], [], [], {}, 0,
                         spares=[{"part_code": "P1", "on_hand": 0, "reorder_level": 2}], rules=[{"rig": "A", "equipment": "Pump", "interval_hours": 10, "hours_since": 11}],
                         certs=[{"person_name": "X", "expiry_date": "2027-05-01"}, {"person_name": "Y", "expiry_date": "2027-05-10"}])
        codes = {a["code"] for a in s["alerts"]}
        self.assertTrue({"spares_low", "maintenance_due", "certs_expired", "certs_expiring"} <= codes)
        self.assertEqual(s["ops"]["certs_expired"], ["X"])
