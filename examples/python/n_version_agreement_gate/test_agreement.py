"""Expected-outcome tests for the agreement gate. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import unittest
import agreement as a


class Arithmetic(unittest.TestCase):
    def test_table_matches_guide(self):
        rows = {r['correlation']: (r['silent_pct'], r['escalated_pct']) for r in a.table()}
        self.assertEqual(rows, {0.0: (0.25, 9.5), 0.3: (1.68, 6.65), 0.6: (3.1, 3.8), 1.0: (5.0, 0.0)})

    def test_simulation_agrees_with_formula(self):
        for r in (0.0, 0.3, 0.6, 1.0):
            exp, sim = a.rates(0.05, 0.05, r), a.simulate(0.05, r)
            self.assertAlmostEqual(exp['silent'], sim['silent'], delta=0.0015)
            self.assertAlmostEqual(exp['escalated'], sim['escalated'], delta=0.003)

    def test_low_escalation_can_mean_high_correlation(self):
        self.assertLess(a.rates(0.05, 0.05, 0.6)['escalated'], a.rates(0.05, 0.05, 0.0)['escalated'])
        self.assertGreater(a.rates(0.05, 0.05, 0.6)['silent'], a.rates(0.05, 0.05, 0.0)['silent'])

    def test_measure_recovers_correlation(self):
        m = a.measure(first_wrong=500, second_wrong=500, both_wrong=310, total=10000)
        self.assertAlmostEqual(m['correlation'], 0.6, places=3)

    def test_impossible_correlation_rejected(self):
        with self.assertRaises(ValueError):
            a.rates(0.05, 0.5, 1.0)


class Gate(unittest.TestCase):
    def test_cases(self):
        out = {k: a.gate(v) for k, v in a.CASES.items()}
        self.assertEqual(out['CASE-5203'], {'action': 'execute'})
        self.assertEqual(out['CASE-5211']['field'], 'approve')
        self.assertEqual(out['CASE-5214']['field'], 'amount')
        self.assertEqual(out['CASE-5220']['action'], 'refuse')

    def test_agreeing_refusal_is_a_refusal(self):
        d = dict(approve=False, amount=0.0, reason_code='not_received', order_total=50.0)
        self.assertEqual(a.gate([d, dict(d)]), {'action': 'refuse'})


if __name__ == '__main__':
    unittest.main()
