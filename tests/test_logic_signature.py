import unittest

from rig_platform.logic import signature as sg
from rigplan.source import Source

PAYLOAD = {"rig": "R1", "date": "2027-05-01", "hours": {"Operating": 24}}


class SignatureTests(unittest.TestCase):
    def test_default_fingerprint_is_12_base32_chars(self):
        f = sg.fingerprint(PAYLOAD)
        self.assertEqual(len(f), 12)
        self.assertTrue(sg.valid_fingerprint_text(f))

    def test_short_fingerprints_refused(self):
        with self.assertRaises(sg.SignatureError):
            sg.fingerprint(PAYLOAD, 10)
        self.assertFalse(sg.valid_fingerprint_text("ABCDEFGHIJ"))

    def test_key_order_does_not_change_it(self):
        a = {"x": 1, "y": {"b": 2, "a": 3}}
        b = {"y": {"a": 3, "b": 2}, "x": 1}
        self.assertEqual(sg.fingerprint(a), sg.fingerprint(b))

    def test_any_change_breaks_verification(self):
        rec = sg.sign_record("R1", "2027-05-01", "cm1", "build-7", PAYLOAD)
        self.assertTrue(sg.verify(rec, PAYLOAD))
        self.assertFalse(sg.verify(rec, {**PAYLOAD, "hours": {"Operating": 23}}))

    def test_build_must_be_logged(self):
        with self.assertRaises(sg.SignatureError):
            sg.sign_record("R1", "2027-05-01", "cm1", "", PAYLOAD)

    def test_review_brute_force_numbers(self):
        """F1/F16 in the review: 21 GH/s; 10 chars about 15 hours; 12 chars about 1.7 years, 8 cards about 11 weeks."""
        src = Source.load()
        _, m = src.grab(r"about (\d+) GH/s for SHA-256")
        rate = int(m.group(1)) * 1e9
        self.assertAlmostEqual(sg.search_seconds(10, rate) / 3600, 15, delta=0.5)
        years = sg.search_seconds(12, rate) / (365.25 * 86400)
        self.assertAlmostEqual(years, 1.7, delta=0.1)
        self.assertAlmostEqual(years * 52.18 / 8, 11, delta=0.6)  # weeks on eight cards
        self.assertEqual(sg.BITS_PER_CHAR * 10, 50)
        self.assertEqual(sg.BITS_PER_CHAR * 12, 60)


if __name__ == "__main__":
    unittest.main()
