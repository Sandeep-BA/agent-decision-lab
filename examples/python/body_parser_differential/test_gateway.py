"""Author: Sandeep Belgavi"""
import random
import unittest
import gateway as g


class GatewayTest(unittest.TestCase):
    def test_mislabelled_bodies_pass_the_split_check(self):
        for h in ({}, {'content-type': 'text/plain'}, {'content-type': 'application/x-www-form-urlencoded'}):
            self.assertEqual(g.outcome(g.split_parsing, 'key-desk', h, g.LARGE), 'served large')

    def test_strict_parser_never_serves_a_model_the_key_lacks(self):
        rng = random.Random(1)
        labels = ['application/json', 'text/plain', '', 'application/x-www-form-urlencoded', 'application/vnd.store+json']
        for _ in range(2000):
            model = rng.choice(['small', 'large'])
            body = ('{"model": "%s"}' % model).encode(rng.choice(['utf-8', 'utf-16', 'utf-8-sig']))
            got = g.outcome(g.single_parse, 'key-desk', {'content-type': rng.choice(labels)}, body)
            self.assertNotEqual(got, 'served large')

    def test_allowed_requests_still_work(self):
        self.assertEqual(g.outcome(g.single_parse, 'key-lead', {'content-type': 'application/json; charset=utf-8'}, g.LARGE), 'served large')

    def test_strict_parser_codes(self):
        run = lambda h, b: g.outcome(g.single_parse, 'key-desk', h, b)
        self.assertEqual(run({}, g.LARGE), '415 unsupported_media_type')
        self.assertEqual(run(g.JSON, b'{"model": "large", "model": "small"}'), '400 duplicate_field')
        self.assertEqual(run(g.JSON, b'{"input": "x"}'), '400 model_required')
        self.assertEqual(run(g.JSON, g.LARGE.decode().encode('utf-16')), '400 invalid_json')
        self.assertEqual(g.outcome(g.single_parse, 'nope', g.JSON, b'{"model": "small"}'), '401 unknown_key')


if __name__ == '__main__':
    unittest.main()
