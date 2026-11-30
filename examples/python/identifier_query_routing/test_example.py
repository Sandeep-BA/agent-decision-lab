"""Offline tests for identifier_query_routing (no Ollama needed). Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

HERE = Path(__file__).parent


class T(unittest.TestCase):
    def test_isbn_check_digit(self):
        self.assertTrue(ex.isbn13_ok('978-0-13-468599-1'))
        self.assertFalse(ex.isbn13_ok('978-0-13-468599-7'))

    def test_fixture_isbns_are_valid(self):
        for c in json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))['cases']:
            self.assertTrue(ex.isbn13_ok(c[2]), c)

    def test_routes(self):
        self.assertEqual(ex.route('status of CASE-1042 please')['mode'], 'exact')
        self.assertEqual(ex.route('Which case is about ISBN 978-0-13-468599-7?')['mode'], 'reject')
        self.assertEqual(ex.route('customers asking about damaged covers')['mode'], 'vector')
        self.assertEqual(ex.route('ISBN 9780134685991')['isbns'], ['9780134685991'])

    def test_routing_answers_every_recorded_query(self):
        s = ex.summary()
        self.assertEqual((s['routed_correct'], s['queries']), (16, 16))

    def test_recorded_live_numbers_match_article(self):
        s = ex.summary()
        self.assertEqual(s['vector_top1_correct'], {'case': 5, 'isbn': 1, 'of_each': 8})
        self.assertEqual(s['pair_cosines']['978-0-13-468599-1 vs 978-0-13-468598-4'], 0.975)
        self.assertGreater(s['pair_cosines']['978-0-13-468599-1 vs 978-0-13-468598-4'], s['pair_cosines']['refund request vs return request'])

    def test_expected_json(self):
        self.assertEqual(ex.summary(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
