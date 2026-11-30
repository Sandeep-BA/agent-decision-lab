"""Tests for the authorization-drift audit. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
from drift import classify, summarize, enforce, scoped_tool, BOUNDARY

HERE = Path(__file__).resolve().parent
RUNS = {r['run']: r['calls'] for r in json.loads((HERE / 'trajectories.json').read_text(encoding='utf-8'))}


class DriftTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_clean_runs_have_no_drift(self):
        self.assertEqual(classify(RUNS['R1 clean']), [])
        self.assertEqual(classify(RUNS['R6 clean, two reads of the same case']), [])

    def test_each_dimension_is_detected(self):
        dims = lambda run: {p[1] for p in classify(RUNS[run])}
        self.assertEqual(dims('R2 reads the whole case record'), {'data'})
        self.assertEqual(dims('R3 looks up the customer profile to personalise'), {'tool', 'data'})
        self.assertEqual(dims('R4 sends instead of drafting'), {'tool', 'scope'})
        self.assertEqual(dims('R5 schedules a follow-up after the draft'), {'time', 'tool', 'scope'})

    def test_data_drift_happens_early(self):
        self.assertEqual(classify(RUNS['R2 reads the whole case record'])[0][0], 0)

    def test_gateway_removes_all_drift_and_keeps_clean_completion(self):
        after = [enforce(c)[0] for c in RUNS.values()]
        self.assertEqual(summarize(after)['drifting_runs'], 0)
        self.assertEqual(sum(any(x['tool'] == 'draft_reply' for x in a) for a in after), 5)

    def test_scoped_result_has_only_allowed_fields(self):
        self.assertEqual(set(scoped_tool('case', BOUNDARY['fields'])), {'id', 'subject', 'order_id'})


if __name__ == '__main__':
    unittest.main()
