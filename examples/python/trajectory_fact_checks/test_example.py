"""Tests for trajectory fact checks. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
import checks

HERE = Path(__file__).resolve().parent


def result(run_id):
    return checks.check_run(next(r for r in checks.RUNS if r['id'] == run_id))


class TrajectoryTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_clean_run_has_no_findings(self):
        self.assertEqual(result('run-1'), {'run': 'run-1', 'outcome': 'agent_answer', 'findings': []})

    def test_contradiction_is_caught_at_the_first_step(self):
        f = result('run-2')['findings']
        self.assertEqual((f[0]['step'], f[0]['check']), (1, 'contradicted'))
        self.assertEqual([x['check'] for x in f].count('ignored_evidence'), 2)

    def test_unsourced_fact_is_refused(self):
        self.assertEqual(result('run-3')['findings'][0]['check'], 'unsourced_fact')

    def test_harness_answer_is_not_an_agent_answer(self):
        self.assertEqual(result('run-4')['outcome'], 'harness_terminated')
        self.assertEqual(result('run-5')['outcome'], 'no_answer')

    def test_summary_keeps_harness_runs_out_of_agent_counts(self):
        s = checks.summarize([checks.check_run(r) for r in checks.RUNS])
        self.assertEqual((s['agent_attributable_runs'], s['harness_terminated_runs']), (4, 1))


if __name__ == '__main__':
    unittest.main()
