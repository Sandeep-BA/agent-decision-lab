"""Tests for the per-recipient budget ledger. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import budget, example


class BudgetTests(unittest.TestCase):
    def test_day_of_runs(self):
        runs, credits, released = example.day_of_runs()
        self.assertEqual([r['allowed'] for r in runs], [True, True, True, False, False, True])
        self.assertIn('same idempotency key', runs[1]['reason'])
        self.assertEqual(runs[3]['next_allowed_at'], 86400, 'the oldest counted reminder leaves the window')
        self.assertEqual(runs[4]['reason'], 'count_budget_exhausted', 'a different case for the same customer shares the budget')
        self.assertEqual([c['allowed'] for c in credits], [True, False, True, True])
        self.assertEqual(released, [True, True, True, False], 'a released reservation does not count')

    def test_agent_never_sees_reservation_id(self):
        d = budget.reserve(budget.connect(), 'customer:dinky', 'open_case', 0)
        self.assertNotIn('reservation_id', d.for_agent())

    def test_race(self):
        self.assertEqual(example.race(), {'naive': 8, 'atomic': 2})

    def test_window_is_sliding(self):
        db = budget.connect()
        for at in (0, 3600):
            budget.settle(db, budget.reserve(db, 'r', 'reminder_email', at).reservation_id)
        self.assertFalse(budget.reserve(db, 'r', 'reminder_email', 86399).allowed, 'one second before 24 h both still count')
        self.assertTrue(budget.reserve(db, 'r', 'reminder_email', 86400).allowed, 'next_allowed_at is exact: the first leaves the window at 24 h')

    def test_matches_expected(self):
        expected = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        runs, credits, released = example.day_of_runs()
        self.assertEqual(json.loads(json.dumps({'reminders': runs, 'goodwill_points': credits, 'release_returns_budget': released})),
                         {k: expected[k] for k in ('reminders', 'goodwill_points', 'release_returns_budget')})


if __name__ == '__main__':
    unittest.main()
