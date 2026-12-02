"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import example
import formats


class Serialization(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_compact_json_is_about_two_thirds_of_pretty_json(self):
        for n in ('5', '25', '100'):
            self.assertTrue(66.0 <= self.r['rows'][n]['compact_json']['o200k_vs_pretty_json_pct'] <= 68.0, n)

    def test_short_keys_cost_more_than_they_save_on_one_row(self):
        one = self.r['rows']['1']
        self.assertGreater(one['short_key_json']['tokens_o200k_base'], one['compact_json']['tokens_o200k_base'])

    def test_json_formats_round_trip_exactly(self):
        for n, fmts in self.r['rows'].items():
            for f in ('pretty_json', 'compact_json', 'short_key_json', 'columnar_json', 'kv_lines'):
                self.assertEqual(fmts[f]['fields_changed_by_round_trip'], {}, (n, f))

    def test_csv_is_smallest_but_loses_types_nesting_and_nulls(self):
        hundred = self.r['rows']['100']
        self.assertEqual(min(hundred, key=lambda f: hundred[f]['tokens_o200k_base']), 'csv')
        self.assertEqual(hundred['csv']['fields_changed_by_round_trip'], {'total': 100, 'items': 100, 'customer_note': 37, 'gift': 100})

    def test_csv_quotes_commas_and_quotes_in_notes(self):
        text = formats.csv_text(formats.rows(5))
        self.assertIn('"Gift wrap, no invoice in the box"', text)
        self.assertIn('"Call before delivery, ""after 5 pm"""', text)


if __name__ == '__main__':
    unittest.main()
