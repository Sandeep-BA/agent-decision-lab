"""Replay tests for the refund workflow versions. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import replay as r


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = r.stored_histories()

    def test_recorded_output(self):
        recorded = json.loads(Path(__file__).with_name('expected_output.json').read_text(encoding='utf-8'))
        self.assertEqual(recorded['v2_marked'], json.loads(json.dumps(r.replay_all(r.refund_v2, self.h))))

    def test_unguarded_change_breaks_in_flight_runs_at_command_2(self):
        report = r.replay_all(r.refund_v2_unguarded, self.h)
        self.assertFalse(report['v1_waiting']['ok'])
        self.assertTrue(report['v1_waiting']['error'].startswith('command 2:'))

    def test_marked_change_replays_every_history(self):
        self.assertTrue(all(v['ok'] for v in r.replay_all(r.refund_v2, self.h).values()))

    def test_old_run_resumes_on_old_path(self):
        _, _, new = r.run(r.refund_v2, self.h['v1_waiting'], {'approval': 'Geetha'})
        self.assertEqual(new, ['approval', 'issue_refund'])

    def test_new_run_takes_new_path(self):
        _, history, new = r.run(r.refund_v2, (), {'approval': 'Geetha'})
        self.assertIn('fraud_check', new)
        self.assertIn(('marker', 'patch', 'fraud-check'), history)

    def test_removing_marker_too_early_fails_replay(self):
        report = r.replay_all(r.refund_v3_marker_removed, self.h)
        self.assertFalse(report['v1_waiting']['ok'])

    def test_prompt_version_is_pinned_per_run(self):
        self.assertEqual(self.h['v1_waiting'][0], ('marker', 'prompt_version', 'prompt-v7'))
        ctx = r.Ctx(self.h['v1_waiting'], r.ACTIVITIES, {}, prompt_version='prompt-v8')
        self.assertEqual(ctx.prompt_version, 'prompt-v7')   # replay keeps the run's original prompt


if __name__ == '__main__':
    unittest.main()
