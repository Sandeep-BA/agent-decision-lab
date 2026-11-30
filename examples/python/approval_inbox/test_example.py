"""Tests for the approval arrival-order model. Author: Sandeep Belgavi."""
import unittest
import model as M


def v(name, **over):
    return M.run_preset(name, **over)['metrics']


class ApprovalInboxTest(unittest.TestCase):
    def test_early_click_is_lost_only_by_drop(self):
        self.assertTrue(v('early_click_drop')['verdict'].startswith('lost'))
        for p in ('memory', 'inbox_case', 'inbox'):
            self.assertEqual(v('early_click_drop', policy=p)['proceededAt'], '6', p)

    def test_memory_buffer_does_not_survive_a_restart(self):
        self.assertEqual(v('early_click_crash')['lost'], 1)
        self.assertEqual(v('early_click_crash', policy='inbox')['proceededAt'], '7')

    def test_keying_by_request_only_applies_an_old_version(self):
        self.assertEqual(v('revise_after_click')['wrongVersion'], 1)
        self.assertEqual(v('revise_after_click', policy='inbox')['wrongVersion'], 0)
        self.assertEqual(v('revise_versioned')['proceededAt'], '30')

    def test_token_requires_a_second_submission(self):
        self.assertEqual((v('token_gated')['refused'], v('token_gated')['proceededAt']), (1, '20'))
        self.assertTrue(v('token_gated', resubmitAfter=0)['verdict'].startswith('refused'))

    def test_first_decision_wins_unless_configured(self):
        self.assertEqual(v('double_click')['outcomes'], 'R1 approve')
        self.assertEqual(v('double_click', duplicates='last')['outcomes'], 'R1 reject')

    def test_after_deadline_is_audit_only(self):
        self.assertEqual((v('late_after_deadline')['escalated'], v('late_after_deadline')['lateIgnored']), (1, 1))

    def test_bad_input_is_rejected(self):
        for bad in ('', '2 decide R1 1 maybe', '2 wait R1', 'x crash'):
            with self.assertRaises(ValueError):
                M.simulate(dict(M.BASE), bad)


if __name__ == '__main__':
    unittest.main()
