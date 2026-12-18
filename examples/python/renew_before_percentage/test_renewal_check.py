"""Tests for renewal_check.py, including cases from the cert-manager pull request 9129 tests. Author: Sandeep Belgavi."""
import unittest

import renewal_check as rc

H, M, S = rc.HOUR, rc.MINUTE, rc.SECOND


class RenewalCheckTest(unittest.TestCase):
    def test_percentage_arithmetic_matches_go(self):
        self.assertEqual(rc.renew_before_from_percentage(H, 5), 3 * M)
        self.assertEqual(rc.renew_before_from_percentage(H, 6), 3 * M + 36 * S)
        self.assertEqual(rc.renew_before_from_percentage(H, 95), 57 * M)
        # No overflow for very long durations, as the Go helper was written for.
        self.assertEqual(rc.renew_before_from_percentage(200 * 365 * rc.DAY, 50), 100 * 365 * rc.DAY)

    def test_the_two_checks_are_mirror_images(self):
        self.assertEqual(rc.validate_v121(H, 5), [])
        self.assertTrue(rc.validate_v122(H, 5))
        self.assertTrue(rc.validate_v121(H, 95))
        self.assertEqual(rc.validate_v122(H, 95), [])

    def test_v122_message(self):
        self.assertEqual(rc.validate_v122(H, 6), ['renewBeforePercentage must result in a renewBefore of at least 5m0s; 6% of 1h0m0s is 3m36s'])

    def test_range(self):
        for pct in (0, 100, -5, 150):
            self.assertEqual(rc.validate_v122(H, pct), ['must be an integer in the range (0,100)'])

    def test_exactly_the_minimum_is_accepted(self):
        self.assertEqual(rc.validate_v122(500 * M, 1), [])

    def test_unchanged_legacy_update_ratchet(self):
        self.assertEqual(rc.validate_v122(H, 5, old=(H, 5)), [])
        self.assertTrue(rc.validate_v122(H, 6, old=(H, 5)))

    def test_scheduler_uses_issued_lifetime_and_precedence(self):
        self.assertEqual(rc.desired_renew_before(8 * H, None, 25), 2 * H)
        self.assertEqual(rc.desired_renew_before(8 * H, 30 * M, 25), 30 * M)
        self.assertEqual(rc.desired_renew_before(9 * H, None, None), 3 * H)
        self.assertEqual(rc.desired_renew_before(H, 2 * H, None), 20 * M)   # renewBefore >= lifetime is ignored

    def test_case_table(self):
        rows = {name: rc.check(d, p, life) for name, d, p, life in rc.CASES}
        self.assertEqual(rows['1h at 5%']['v1_21_create'], 'accepted')
        self.assertEqual(rows['1h at 5%']['v1_22_create'], 'rejected')
        self.assertEqual(rows['1h at 5%']['scheduler_renew_before'], '3m0s')
        self.assertEqual(rows['2h at 4%']['v1_22_create'], 'rejected')
        self.assertEqual(rows['1h at 9%']['scheduler_renew_before'], '5m24s')


if __name__ == '__main__':
    unittest.main()
