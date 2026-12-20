"""Author: Sandeep Belgavi."""
import random
import unittest

import rules as r


class RuleVersionTest(unittest.TestCase):
    def test_order_date_decides(self):
        db = r.sample()
        got = [r.decide_return(db, c, record=False)['outcome'] for c in r.CASES]
        self.assertEqual(got, ['accept', 'accept', 'accept', 'refuse'])

    def test_todays_rule_refuses_old_orders(self):
        db = r.sample()
        got = [r.decide_return(db, c, 'decided_on', record=False)['outcome'] for c in r.CASES]
        self.assertEqual(got, ['refuse', 'accept', 'refuse', 'refuse'])

    def test_boundary_day_has_one_version(self):
        db = r.sample()
        self.assertEqual(r.in_force(db, 'return_window_days', '2026-11-30')[0], 30)
        self.assertEqual(r.in_force(db, 'return_window_days', '2026-12-01')[0], 14)

    def test_missing_period_is_an_error(self):
        with self.assertRaises(LookupError):
            r.in_force(r.sample(), 'return_window_days', '2025-12-31')

    def test_a_version_is_not_visible_before_it_was_known(self):
        self.assertEqual(r.in_force(r.sample(), 'return_window_days', '2026-12-05', '2026-11-14')[0], 30)

    def test_correction_keeps_the_replay_and_lists_the_case(self):
        db = r.connect()
        r.publish(db, 'return_window_days', 30, '2026-01-01', '2026-01-01')
        r.publish(db, 'return_window_days', 10, '2026-12-01', '2026-11-15')
        case = dict(id='CASE-9405', ordered_on='2026-12-01', delivered_on='2026-12-02', requested_on='2026-12-14', decided_on='2026-12-14')
        self.assertEqual(r.decide_return(db, case)['outcome'], 'refuse')
        r.publish(db, 'return_window_days', 14, '2026-12-01', '2026-12-16')
        self.assertEqual(r.decide_return(db, case, record=False)['outcome'], 'refuse')
        self.assertEqual(r.decide_return(db, case, known_at='2026-12-16', record=False)['outcome'], 'accept')
        self.assertEqual(r.affected_by_correction(db, 'return_window_days'), [('CASE-9405', 10, 14, 'refuse')])

    def test_random_publishing_never_leaves_a_hole_or_overlap(self):
        rng = random.Random(20)
        for _ in range(60):
            db = r.connect()
            r.publish(db, 'k', 0, '2026-01-01', '2026-01-01')
            for step in range(12):
                a, b = sorted(rng.sample(range(1, 29), 2))
                end = rng.choice([f'2026-02-{b:02}', r.FOREVER])
                r.publish(db, 'k', step + 1, f'2026-02-{a:02}', f'2026-03-{step + 1:02}', end)
                self.assertEqual(r.gaps(db, 'k'), [])
                for day in (1, 14, 28):
                    r.in_force(db, 'k', f'2026-02-{day:02}')


if __name__ == '__main__':
    unittest.main()
