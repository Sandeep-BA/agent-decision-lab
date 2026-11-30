"""Offline tests for failure-prefix early stopping. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex
import model


class EarlyStopTest(unittest.TestCase):
    def test_subsequence_match_is_ordered_not_contiguous(self):
        self.assertEqual(model.contains(['NAVIGATE', 'CLICK', 'TYPE', 'CLICK'], ('NAVIGATE', 'CLICK', 'CLICK')), [1, 2, 4])
        self.assertIsNone(model.contains(['CLICK', 'NAVIGATE'], ('NAVIGATE', 'CLICK')))

    def test_closed_patterns_drop_shorter_patterns_with_identical_support(self):
        tr = model.parse_traces('train f: NAVIGATE CLICK CLICK\ntrain f: NAVIGATE CLICK CLICK\ntrain s: NAVIGATE TYPE\ntest s: NAVIGATE')
        lib, closed, frequent = model.mine([t for t in tr if t['role'] == 'train'], 3, 5, 0.5)
        names = [e['pattern'] for e in lib]
        # CLICK, CLICK > CLICK and NAVIGATE > CLICK occur in exactly the same two traces as NAVIGATE > CLICK > CLICK: not closed.
        self.assertEqual(names, ['NAVIGATE > CLICK > CLICK', 'NAVIGATE'])
        for gone in ('CLICK', 'CLICK > CLICK', 'NAVIGATE > CLICK'):
            self.assertNotIn(gone, names)
        # NAVIGATE survives closure because it also occurs in the success trace (support 3, precision 2/3).
        self.assertEqual(lib[1]['precision'], 0.667)

    def test_recommended_operating_point(self):
        m = model.preset('recommended')['metrics']
        self.assertEqual((m['terminated'], m['falsePositives'], m['precision'], m['tokenSavingsPct']), (5, 0, 1.0, 39.5))

    def test_lower_threshold_kills_successful_runs(self):
        self.assertEqual(model.preset('loose')['metrics']['falsePositives'], 5)

    def test_short_prefix_is_ambiguous(self):
        self.assertEqual(model.preset('short_prefix')['metrics']['precision'], 0.545)

    def test_library_does_not_transfer_to_an_agent_that_fails_differently(self):
        m = model.preset('shifted_agent')['metrics']
        self.assertEqual((m['terminated'], m['recall']), (0, 0.0))

    def test_threshold_curve_is_monotone(self):
        c = ex.sweep()['threshold_curve_K5']
        self.assertEqual([x['terminated'] for x in c], sorted([x['terminated'] for x in c], reverse=True))

    def test_expected_json_is_current(self):
        exp = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))
        self.assertEqual(exp, json.loads(json.dumps(ex.sweep())))


if __name__ == '__main__':
    unittest.main()
