"""Expected outcomes of the time-ordered ID model. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
from model import run, run_preset, BASE

HERE = Path(__file__).resolve().parent
M = lambda name: run_preset(name)['metrics']


class ClockStepTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_ignoring_the_step_reissues_every_id_in_the_replayed_window(self):
        m = M('step_back_ignore')
        self.assertEqual(m['duplicates'], 300 * 4)
        self.assertEqual(m['out_of_order'], 1)

    def test_refusing_rejects_the_window_and_issues_no_duplicates(self):
        m = M('step_back_refuse')
        self.assertEqual((m['duplicates'], m['refused']), (0, 299 * 4))

    def test_waiting_delays_instead(self):
        m = M('step_back_wait')
        self.assertEqual((m['duplicates'], m['refused'], m['max_wait_ms']), (0, 0, 299))

    def test_logical_clock_runs_ahead_by_the_step(self):
        m = M('step_back_logical')
        self.assertEqual((m['duplicates'], m['refused'], m['requests_waited'], m['max_lead_ms']), (0, 0, 0, 299))
        self.assertEqual(M('small_step_logical')['max_lead_ms'], 4)

    def test_rate_above_sequence_capacity(self):
        w, l = M('sequence_exhaustion_wait'), M('sequence_exhaustion_logical')
        self.assertEqual(w['last_finish_ms'], 2999)     # backlog: 12,000 IDs at 4 per ms take 3,000 ms
        self.assertEqual(l['max_lead_ms'], 1000)        # the logical clock drifts ahead instead

    def test_only_the_stepped_worker_duplicates(self):
        rows = run_preset('four_workers_ignore')['rows']
        self.assertEqual([r['duplicates'] for r in rows], [600, 0, 0, 0])

    def test_no_step_no_problem(self):
        m = M('no_step_ignore')
        self.assertEqual((m['duplicates'], m['out_of_order'], m['refused']), (0, 0, 0))

    def test_invalid_inputs(self):
        for bad in ({'strategy': 'retry'}, {'seq_bits': 0}, {'step_at_ms': 5000}, {'rate_per_ms': 1.5}, {'duration_ms': 60000, 'rate_per_ms': 64}):
            with self.assertRaises(ValueError, msg=str(bad)):
                run(dict(BASE, **bad))


if __name__ == '__main__':
    unittest.main()
