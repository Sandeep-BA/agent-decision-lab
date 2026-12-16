"""Tests: every vector of the upstream AmbiguousPathTest (Quarkus pull request 59370). Author: Sandeep Belgavi."""
import unittest

from ambiguous_path import contains_encoded_semicolon, is_ambiguous

NOT_AMBIGUOUS = [
    '/', '/api/users/1/orders', '/api;x/users/1/orders', '/api/users;v=1', '/files/a%2Fb', '/files/a%2fb/c',
    '/api/%C4%AE%C4%AE', '/api/caf%C3%A9', '/api/a%20b', '/api/a%2541', '/api/admin%3Bx', '/api/..x/.y', '/api/x..',
]
AMBIGUOUS = [
    '/api/users/..;/orders', '/api;x/users/..;/orders', '/api/users/..;x=1/orders', '/api/users/.;/orders', '/api/users/..;',
    '/api;x/users/%252e%252e/orders', '/api/users/%252e%252e/orders', '/admin/%252E%252E/public/x',
    '/api/users%2F..%2Forders', '/api/users%252F..%252Forders', '/static-secret%2F..%2Fpublic.html',
    '/api;x/users%2F1', '/api/resource;x=%2F..%2F..%2Fpublic',
    '/api/admin/..%3B/public',
    '/static-secret%5Chtml', '/api\\admin', '/api/admin%00/data',
]
ENCODED_SEMICOLON = ['/api2/public%3Bx', '/api2/public%3bx', '/api2/public%253Bx', '/api2;x/public%3Bx/y']
NO_ENCODED_SEMICOLON = ['/api2/public', '/api2/public;x', '/api2;x=%3B/public', '/api2/publi%2563', '/api2/a%2Fb']


class AmbiguousPathTest(unittest.TestCase):
    def test_counts_match_the_guide(self):
        self.assertEqual((len(AMBIGUOUS), len(NOT_AMBIGUOUS)), (17, 13))

    def test_allowed(self):
        for p in NOT_AMBIGUOUS:
            with self.subTest(p=p):
                self.assertFalse(is_ambiguous(p))

    def test_rejected(self):
        for p in AMBIGUOUS:
            with self.subTest(p=p):
                self.assertTrue(is_ambiguous(p))

    def test_encoded_semicolon(self):
        for p in ENCODED_SEMICOLON:
            with self.subTest(p=p):
                self.assertTrue(contains_encoded_semicolon(p))
        for p in NO_ENCODED_SEMICOLON:
            with self.subTest(p=p):
                self.assertFalse(contains_encoded_semicolon(p))

    def test_utf8_is_not_truncated_to_a_dot(self):
        # U+012E encoded twice must not decode to '.', the reason decoding works on UTF-8 bytes
        self.assertFalse(is_ambiguous('/api/%C4%AE%C4%AE'))


if __name__ == '__main__':
    unittest.main()
