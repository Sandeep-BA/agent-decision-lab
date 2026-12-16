"""Expected-outcome tests for the shedding model and criticality helpers. Author: Sandeep Belgavi.
Run: python -m unittest -v"""
import unittest

from criticality import admit, criticality_for_run, tool_headers
from shedding_model import simulate


class SheddingModelTest(unittest.TestCase):
    def test_fifo_rejects_every_class_equally(self):
        r = simulate(policy='fifo')
        for c in ('staff', 'live_agent', 'background_agent'):
            self.assertEqual(r[c]['rejected_pct_of_sent'], 23.1, c)
        self.assertEqual(r['backend_load_per_s'], 130.0)

    def test_criticality_protects_people(self):
        r = simulate()
        self.assertEqual(r['staff']['rejected_pct_of_sent'], 0.0)
        self.assertEqual(r['live_agent']['rejected_pct_of_sent'], 0.0)
        self.assertEqual(r['background_agent']['rejected_pct_of_sent'], 60.0)
        self.assertEqual(r['background_agent']['accepted_per_s'], 20.0)

    def test_retries_amplify_load(self):
        f = simulate(policy='fifo', retries=3)
        self.assertEqual((f['staff']['rejected_pct_of_sent'], f['background_agent']['sent_per_s'], f['backend_load_per_s']), (39.8, 80.4, 166.4))
        c = simulate(retries=3)
        self.assertEqual((c['background_agent']['sent_per_s'], c['backend_load_per_s']), (161.7, 241.7))
        self.assertEqual(c['staff']['rejected_pct_of_sent'], 0.0)

    def test_client_throttle_cuts_retry_load(self):
        r = simulate(retries=3, throttle=True)
        self.assertEqual((r['background_agent']['sent_per_s'], r['backend_load_per_s']), (43.6, 123.6))
        self.assertEqual(r['background_agent']['accepted_per_s'], 20.0)

    def test_under_capacity_nothing_is_shed(self):
        r = simulate(background=10.0)
        for c in ('staff', 'live_agent', 'background_agent'):
            self.assertEqual(r[c]['rejected_pct_of_sent'], 0.0, c)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            simulate(policy='lifo')
        with self.assertRaises(ValueError):
            simulate(k=0.5)


class CriticalityHelpersTest(unittest.TestCase):
    def test_run_label_and_header(self):
        self.assertEqual(criticality_for_run('chat_turn'), 'CRITICAL')
        self.assertEqual(criticality_for_run('case_sweep'), 'SHEDDABLE_PLUS')
        self.assertEqual(criticality_for_run('unknown'), 'SHEDDABLE')
        self.assertEqual(tool_headers('CRITICAL'), {'x-request-criticality': 'CRITICAL'})

    def test_admission_thresholds(self):
        self.assertTrue(admit('CRITICAL', 0.90))
        self.assertFalse(admit('SHEDDABLE_PLUS', 0.85))
        self.assertTrue(admit('SHEDDABLE_PLUS', 0.75))
        self.assertFalse(admit('made-up', 0.75))


if __name__ == '__main__':
    unittest.main()
