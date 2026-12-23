"""Tests for resume_probe.py. Author: Sandeep Belgavi. No model is called."""
import unittest

from anthropic.lib.middleware import BetaAutoResumeMiddleware

from resume_probe import CHUNKS, run


class ResumeProbeTest(unittest.TestCase):
    def test_without_middleware_one_cut_response(self):
        r = run()
        self.assertEqual((r['requests'], r['stop_reason'], r['complete']), (1, 'max_tokens', False))
        self.assertEqual(r['log'][0]['beta'], '')
        self.assertIsNone(r['log'][0]['resumption'])

    def test_three_resumes_return_whole_turn(self):
        r = run(BetaAutoResumeMiddleware(max_resumes=3))
        self.assertEqual((r['requests'], r['stop_reason'], r['complete']), (3, 'end_turn', True))
        self.assertEqual(r['output_tokens'], 75)  # usage is the total of the turn
        self.assertEqual(r['input_tokens'], 40 + 65 + 90)

    def test_max_tokens_applies_per_request(self):
        r = run(BetaAutoResumeMiddleware(max_resumes=3))
        self.assertEqual([e['max_tokens'] for e in r['log']], [25, 25, 25])

    def test_resume_sends_token_and_joined_assistant_content(self):
        log = run(BetaAutoResumeMiddleware(max_resumes=3))['log']
        self.assertEqual(log[0]['resumption'], {'type': 'enabled'})
        self.assertEqual([e['resumption'].get('token') for e in log], [None, 'tok-1', 'tok-2'])
        self.assertEqual([e['assistant_blocks'] for e in log], [0, 1, 2])
        self.assertTrue(all('resumption-2026-10-08' in e['beta'] for e in log))

    def test_limit_returns_partial_turn(self):
        r = run(BetaAutoResumeMiddleware(max_resumes=1))
        self.assertEqual((r['requests'], r['stop_reason']), (2, 'max_tokens'))
        self.assertEqual(r['text_chars'], len(CHUNKS[0]) + len(CHUNKS[1]))

    def test_no_token_no_resume(self):
        r = run(BetaAutoResumeMiddleware(max_resumes=3), tokens=False)
        self.assertEqual((r['requests'], r['complete']), (1, False))

    def test_should_resume_can_refuse(self):
        r = run(BetaAutoResumeMiddleware(should_resume=lambda ctx: ctx.resumes_taken.get('max_tokens', 0) < 1))
        self.assertEqual(r['requests'], 2)


if __name__ == '__main__':
    unittest.main()
