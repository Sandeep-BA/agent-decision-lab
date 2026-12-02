"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest

import catalog
import example


class ExampleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads(json.dumps(example.main()))

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.result, json.load(f))

    def test_catalog_shape(self):
        names = [t['name'] for t in catalog.CATALOG]
        self.assertEqual(len(names), 120)
        self.assertEqual(len(set(names)), 120)
        for n in catalog.ALWAYS_ON:
            self.assertIn(n, names)

    def test_always_on_is_a_small_fraction(self):
        self.assertLess(self.result['always_on_tokens_per_request'] * 10, self.result['catalog_tokens_per_request'])

    def test_keywords_improve_search_and_leave_measured_misses(self):
        plain, tuned = self.result['search_recall']['plain'], self.result['search_recall']['with_keywords']
        self.assertEqual((plain['top_5'], tuned['top_5']), ('15/20', '18/20'))
        self.assertEqual(len(self.result['search_misses_top5']['with_keywords']), 2)

    def test_search_is_deterministic(self):
        s = catalog.Search(catalog.CATALOG, with_keywords=True)
        self.assertEqual(s.rank('where is my parcel', 5), s.rank('where is my parcel', 5))
        self.assertEqual(s.rank('zzzz unknown words', 5), [])

    def test_on_demand_conversation_is_cheaper(self):
        c = self.result['conversation_12_turns']
        self.assertLess(c['on_demand_tokens'] * 5, c['full_catalog_tokens'])

    def test_prefix_cache_model(self):
        c = self.result['prefix_cache_model']
        totals = {d: (c[d]['context_tokens_total'], c[d]['uncached_tokens_total']) for d in example.DESIGNS}
        self.assertEqual(totals, {'full_catalog': (201204, 18692), 'deferred_appended_inline': (58051, 7537),
                                  'client_rebuilds_tools_section': (58051, 19542)})
        # Rebuilding the tools section mid-conversation reprocesses more than sending the whole catalog every time.
        self.assertGreater(totals['client_rebuilds_tools_section'][1], totals['full_catalog'][1])
        loads = [r['turn'] for r in c['client_rebuilds_tools_section']['rows'] if r['definitions_added']]
        self.assertEqual(loads, [2, 4, 7, 9])


if __name__ == '__main__':
    unittest.main()
