"""Offline checks on the recorded PostgreSQL 18.4 plans. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
from example import summarise

HERE = Path(__file__).resolve().parent
S = summarise(json.loads((HERE / 'recorded_pg18.json').read_text(encoding='utf-8')))
T = S['index_usable']


class LikePrefixIndexTest(unittest.TestCase):
    def test_recorded_under_a_non_c_collation(self):
        self.assertTrue(S['server_version'].startswith('18.'))
        self.assertEqual(S['collation'], 'en-US')

    def test_default_btree_serves_order_and_range_but_not_like(self):
        self.assertFalse(T['default_btree']['like_prefix'])
        self.assertTrue(T['default_btree']['order_by_limit'])
        self.assertTrue(T['default_btree']['range_ge_lt'])

    def test_collate_in_the_query_does_not_help_a_default_index(self):
        self.assertFalse(T['default_btree']['like_prefix_collate_c'])

    def test_pattern_ops_and_c_collation_serve_like_not_order(self):
        for s in ('text_pattern_ops', 'collate_c_btree'):
            self.assertTrue(T[s]['like_prefix'], s)
            self.assertTrue(T[s]['starts_with_operator'], s)
            self.assertFalse(T[s]['order_by_limit'], s)
            self.assertFalse(T[s]['range_ge_lt'], s)

    def test_ilike_uses_none_of_them(self):
        self.assertFalse(any(row['ilike_prefix'] for row in T.values()))

    def test_only_two_indexes_cover_everything(self):
        self.assertEqual(S['setups_covering_like_order_and_range'], ['default_plus_pattern_ops'])


if __name__ == '__main__':
    unittest.main()
