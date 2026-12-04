import unittest

from rig_platform.logic import proposals as pr


class ProposalTests(unittest.TestCase):
    def test_requester_is_the_session_user(self):
        p = pr.create("P1", "ana", "order spares", True, ["WO-1"])
        self.assertEqual(p.requester, "ana")
        with self.assertRaises(pr.ProposalError):
            pr.create("P2", "ana", "x", False, claimed_requester="bo")

    def test_no_self_approval(self):
        p = pr.create("P1", "ana", "order spares", True, ["WO-1"])
        with self.assertRaises(pr.ProposalError):
            pr.approve(p, "ana")
        self.assertEqual(pr.approve(p, "bo").status, "Approved")

    def test_ai_drafted_needs_sources(self):
        with self.assertRaises(pr.ProposalError):
            pr.create("P1", "ana", "x", True, [])
        self.assertEqual(pr.create("P1", "ana", "x", False).sources, ())

    def test_only_pending_can_be_decided(self):
        p = pr.approve(pr.create("P1", "ana", "x", False), "bo")
        with self.assertRaises(pr.ProposalError):
            pr.approve(p, "cy")
        with self.assertRaises(pr.ProposalError):
            pr.reject(p, "cy")

    def test_approval_screen_shows_mark_and_sources(self):
        s = pr.approval_screen(pr.create("P1", "ana", "x", True, ["WO-1", "WO-2"]))
        self.assertTrue(s["ai_drafted"])
        self.assertEqual(s["sources"], ["WO-1", "WO-2"])
        self.assertEqual(s["requested_by"], "ana")


if __name__ == "__main__":
    unittest.main()
