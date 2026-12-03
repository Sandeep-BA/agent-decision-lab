"""Tests for analysis.py on the synthetic sessions. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import analysis, make_sessions

HERE = Path(__file__).resolve().parent


class EffortVersusQuality(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = make_sessions.make()
        cls.r = analysis.report(cls.rows)

    def test_fixture_file_matches_generator(self):
        self.assertEqual(json.loads((HERE / 'sessions.json').read_text(encoding='utf-8')), self.rows)

    def test_report_matches_expected(self):
        self.assertEqual(json.loads((HERE / 'expected.json').read_text(encoding='utf-8')), json.loads(json.dumps(self.r)))

    def test_gap_disappears_among_finished_sessions(self):
        p, f = self.r['plain']['quality'], self.r['framed']['quality']
        self.assertGreater(p['task_averaged'] - f['task_averaged'], 0.2)
        self.assertLess(abs(p['finished_only'] - f['finished_only']), 0.01)
        self.assertEqual(f['capped'], 4)

    def test_effort_interval_excludes_zero_but_quality_interval_does_not(self):
        q, t = self.r['framed_minus_plain']['pass'], self.r['framed_minus_plain']['turns']
        self.assertLess(q['ci95'][0], 0)
        self.assertGreater(q['ci95'][1], 0)
        self.assertGreater(t['ci95'][0], 0)

    def test_weighting_rules_differ_when_cells_are_unequal(self):
        rows = [{'task': 'A', 'condition': 'x', 'passed': 1, 'capped': 0},
                {'task': 'B', 'condition': 'x', 'passed': 0, 'capped': 0},
                {'task': 'B', 'condition': 'x', 'passed': 0, 'capped': 0},
                {'task': 'B', 'condition': 'x', 'passed': 0, 'capped': 0}]
        q = analysis.pass_rates(rows, 'x')
        self.assertEqual((q['task_averaged'], q['pooled']), (0.5, 0.25))


if __name__ == '__main__':
    unittest.main()
