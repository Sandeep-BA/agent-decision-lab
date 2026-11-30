"""Tests for the case-view snapshot example. Author: Sandeep Belgavi."""
import unittest
import example as X


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        self.r = X.scenario()

    def test_full_replay_sees_the_pending_refund(self):
        self.assertEqual(self.r['full_replay'], {'events_read': 930, 'pending_refunds': ['RF-77']})

    def test_old_snapshot_hides_it_and_reads_only_the_tail(self):
        n = self.r['naive_v1_snapshot_plus_tail']
        self.assertEqual((n['events_read'], n['pending_refunds'], n['agent_would_offer_refund_again']), (30, [], True))

    def test_version_check_rebuilds_instead(self):
        c = self.r['checked_with_v1_snapshot']
        self.assertEqual((c['events_read'], c['pending_refunds']), (930, ['RF-77']))
        self.assertTrue(c['how'].startswith('rebuilt'))

    def test_matching_snapshot_is_fast_and_correct(self):
        c = self.r['checked_with_v2_snapshot']
        self.assertEqual((c['events_read'], c['how'], c['pending_refunds']), (30, 'snapshot used', ['RF-77']))

    def test_replay_equivalence_holds_for_one_version(self):
        self.assertEqual(self.r['equivalence_failures_v2_every_100'], [])

    def test_every_v1_cut_after_the_request_misleads(self):
        self.assertEqual(self.r['v1_snapshot_cuts_that_mislead_at_read'], [200, 300, 400, 500, 600, 700, 800, 900])

    def test_tampered_snapshot_is_not_trusted(self):
        ev = X.make_stream(1000)
        snap = X.take_snapshot(ev, 2, 900)
        snap['state']['pending_refunds'] = []
        self.assertTrue(X.load_checked(ev, snap, 2)[2].startswith('rebuilt'))


if __name__ == '__main__':
    unittest.main()
