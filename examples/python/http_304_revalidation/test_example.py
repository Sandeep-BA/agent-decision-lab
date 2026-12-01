"""Expected outcomes for the 304 revalidation example (real HTTP on 127.0.0.1). Author: Sandeep Belgavi."""
import json
import unittest

import example


class RevalidationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = example.build()
        cls.c = cls.out['caches']

    def test_matches_expected_json(self):
        got = dict(self.out)
        got.pop('python')
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(got, json.load(f))

    def test_rfc9111_keeps_body_and_takes_new_freshness(self):
        s = self.c['rfc9111']['stats']
        self.assertEqual((s['origin_requests'], s['not_modified'], s['wrong_body']), (4, 2, 0))
        self.assertEqual(self.c['rfc9111']['steps'][2]['stored_max_age'], 60)

    def test_storing_the_304_serves_empty_bodies(self):
        self.assertEqual(self.c['replace']['stats']['wrong_body'], 7)
        self.assertEqual(self.c['replace']['steps'][3]['bytes'], 0)

    def test_merging_content_length_truncates(self):
        self.assertEqual(self.c['merge_all']['stats']['wrong_body'], 7)

    def test_ignoring_304_headers_costs_origin_requests(self):
        s = self.c['keep_old']['stats']
        self.assertEqual((s['origin_requests'], s['wrong_body']), (7, 0))

    def test_every_cache_sees_the_new_edition(self):
        for k in example.revalidate.POLICIES:
            step = next(x for x in self.c[k]['steps'] if x['t'] == 70)
            self.assertEqual((step['via'], step['bytes'], step['correct']), ('200', 119, True), k)

    def test_urllib_raises_on_304(self):
        self.assertEqual(self.out['urllib'], 'raised HTTPError 304, body 0 bytes')


if __name__ == '__main__':
    unittest.main()
