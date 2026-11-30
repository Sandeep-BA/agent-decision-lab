"""Tests for effect-based approval routing. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

EXPECTED = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))


class RoutingTest(unittest.TestCase):
    def test_expected(self):
        self.assertEqual(ex.main(), EXPECTED)

    def test_generator_is_deterministic(self):
        self.assertEqual(ex.history()[:5], ex.history()[:5])
        self.assertEqual(len(ex.history()), 600)

    def test_confidence_never_removes_an_effect_review(self):
        rows = ex.history()[300:]
        for policy in ('confidence_adds', 'calibrated_relief'):
            for r in rows:
                if ex.needs_person_by_effect(r):
                    single = ex.evaluate(policy, [r], ex.calibration(ex.history()[:300]))
                    self.assertEqual(single['reviews'], 1, (policy, r['id']))

    def test_overconfident_top_bucket(self):
        top = EXPECTED['calibration_on_first_300']['0.9']
        self.assertGreater(top['stated_mean'], top['observed'])
        self.assertLess(top['wilson_lower'], ex.TARGET)

    def test_wilson_bounds(self):
        self.assertEqual(ex.wilson_lower(0, 0), 0.0)
        self.assertAlmostEqual(ex.wilson_lower(100, 100), 0.963, places=3)
        self.assertLess(ex.wilson_lower(95, 100), 0.95)


if __name__ == '__main__':
    unittest.main()
