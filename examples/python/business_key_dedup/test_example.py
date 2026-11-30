"""Tests for business-key deduplication. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example, returns


class BusinessKeyTests(unittest.TestCase):
    def outcomes(self, s):
        return [(x['return_id'], x['outcome']) for x in s['steps']]

    def test_request_id_alone_lets_a_replan_duplicate(self):
        self.assertEqual(self.outcomes(example.story(False)), [(1, 'created'), (1, 'replayed'), (2, 'created'), (3, 'created'), (4, 'created')])

    def test_business_key_returns_the_open_return(self):
        self.assertEqual(self.outcomes(example.story(True)), [(1, 'created'), (1, 'replayed'), (1, 'existing'), (1, 'existing'), (2, 'created')])

    def test_unnormalised_key_misses_the_hyphenated_isbn(self):
        self.assertEqual(self.outcomes(example.story(True, normalise=False))[3], (2, 'created'))

    def test_concurrent_agents_create_one(self):
        self.assertEqual(example.race(), {'created': 1, 'existing': 5})

    def test_isbn_check_digit(self):
        self.assertEqual(returns.isbn13('978-0-306-40615-7'), '9780306406157')
        with self.assertRaises(ValueError):
            returns.isbn13('978-0-306-40615-8')

    def test_matches_expected(self):
        e = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        self.assertEqual(json.loads(json.dumps(example.story(True))), e['business_key'])
        self.assertEqual(json.loads(json.dumps(example.story(False))), e['request_id_only'])


if __name__ == '__main__':
    unittest.main()
