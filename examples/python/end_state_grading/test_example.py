"""Offline tests for end-state grading versus trajectory matching. Author: Sandeep Belgavi."""
import unittest
import example as ex


class EndStateGradingTest(unittest.TestCase):
    def setUp(self):
        self.t = ex.grade_all()
        self.d = ex.disagreements(self.t)

    def test_reference_run_passes_every_grader(self):
        self.assertEqual({k: v for k, v in self.t['R1 same as reference'].items() if k != 'problems'},
                         {'EXACT': True, 'IN_ORDER': True, 'ANY_ORDER': True, 'END_STATE': True})

    def test_valid_alternatives_fail_strict_matching(self):
        self.assertEqual(self.d['EXACT']['false_fail'], ['R2 checks the return first', 'R5 uses search_orders'])
        self.assertTrue(self.t['R5 uses search_orders']['END_STATE'])

    def test_in_order_passes_a_double_refund(self):
        self.assertEqual(self.d['IN_ORDER']['false_pass'], ['R3 refunds twice'])

    def test_any_order_misses_an_ordering_rule_the_end_state_check_keeps(self):
        self.assertIn('R7 refunds before the return arrives', self.d['ANY_ORDER']['false_pass'])
        self.assertEqual(self.t['R7 refunds before the return arrives']['problems'], ['refund issued before the return was confirmed'])

    def test_exact_never_false_passes_here_but_fails_valid_runs(self):
        self.assertEqual(self.d['EXACT']['false_pass'], [])

    def test_matchers_on_small_cases(self):
        a, b, c = ('a', {}), ('b', {}), ('c', {})
        self.assertTrue(ex.in_order([a, c, b], [a, b]))
        self.assertFalse(ex.in_order([b, a], [a, b]))
        self.assertTrue(ex.any_order([b, a, a], [a, b]))
        self.assertFalse(ex.any_order([a], [a, a]))


if __name__ == '__main__':
    unittest.main()
