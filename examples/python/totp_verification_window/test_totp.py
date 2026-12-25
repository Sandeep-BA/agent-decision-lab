"""Tests for totp.py. Author: Sandeep Belgavi.

RFC 6238 Appendix B vectors (SHA-1, 8 digits) prove the generator. The pyotp cross-check runs only if pyotp is installed.
"""
import base64
import unittest

import totp as T

RFC_KEY = ''.join(str(i % 10) for i in range(1, 21)).encode()  # the RFC 6238 SHA-1 test key, digits 1..0 twice
RFC_VECTORS = {59: '94287082', 1111111109: '07081804', 1111111111: '14050471',
               1234567890: '89005924', 2000000000: '69279037', 20000000000: '65353130'}
KEY = '-'.join(['belgavi', 'book', 'store', 'demo']).encode()  # synthetic
T0 = 1_798_200_000  # step-aligned instant

try:
    import pyotp
except ImportError:  # optional
    pyotp = None


class TotpTests(unittest.TestCase):
    def test_rfc6238_vectors(self):
        for t, want in RFC_VECTORS.items():
            self.assertEqual(T.totp(RFC_KEY, t, digits=8), want, t)

    def test_window_without_guard_accepts_the_same_code_repeatedly(self):
        v = T.Verifier(KEY, window=1, replay_guard=False)
        code = T.totp(KEY, T0)
        self.assertEqual([v.verify(code, T0 + dt)[1] for dt in (0, 20, 45, 59)], ['accepted'] * 4)
        self.assertEqual(v.verify(code, T0 + 60)[1], 'refused_no_match')

    def test_guard_refuses_replay_but_accepts_the_next_code(self):
        v = T.Verifier(KEY, window=1)
        self.assertTrue(v.verify(T.totp(KEY, T0), T0)[0])
        self.assertEqual(v.verify(T.totp(KEY, T0), T0 + 10)[1], 'refused_replay')
        self.assertTrue(v.verify(T.totp(KEY, T0 + 30), T0 + 31)[0])

    def test_guard_refuses_an_older_step_after_a_newer_one(self):
        v = T.Verifier(KEY, window=1)
        self.assertTrue(v.verify(T.totp(KEY, T0 + 30), T0 + 30)[0])
        self.assertEqual(v.verify(T.totp(KEY, T0), T0 + 30)[1], 'refused_replay')

    def test_window_tolerates_one_step_of_skew_only(self):
        self.assertEqual(T.Verifier(KEY, window=1).verify(T.totp(KEY, T0 + 40), T0)[2], 1)
        self.assertEqual(T.Verifier(KEY, window=1).verify(T.totp(KEY, T0 + 70), T0)[1], 'refused_no_match')

    def test_acceptance_seconds(self):
        self.assertEqual([T.acceptance_seconds(w) for w in (0, 1, 2)], [30, 90, 150])

    @unittest.skipUnless(pyotp, 'pyotp not installed')
    def test_pyotp_agrees_and_has_no_replay_state(self):
        b32 = base64.b32encode(KEY).decode()
        p = pyotp.TOTP(b32)
        self.assertEqual(p.at(T0), T.totp(KEY, T0))
        code = p.at(T0)
        # pyotp.verify is stateless: the same code verifies twice inside the window.
        self.assertTrue(p.verify(code, for_time=T0, valid_window=1))
        self.assertTrue(p.verify(code, for_time=T0 + 45, valid_window=1))
        self.assertFalse(p.verify(code, for_time=T0 + 60, valid_window=1))


if __name__ == '__main__':
    unittest.main()
