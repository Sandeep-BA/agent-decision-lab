"""Tests for the deny-list universe model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import shard


def missing_by_count(s, field, value):
    """The end-to-end check: total objects - equal count - not-equal count. Non-zero means lost IDs."""
    return len(s.rows) - len(s.equal(field, value)) - len(s.not_equal(field, value))


class DenyListTests(unittest.TestCase):
    def test_recorded_output(self):
        recorded = json.loads(Path(__file__).with_name('expected_output.json').read_text(encoding='utf-8'))
        self.assertEqual(recorded["scenarios"], [shard.scenario(p, w) for p in ("prune_all", "watermark") for w in (True, False)])
        self.assertEqual(recorded["failed_write_under_watermark"], shard.failed_write())

    def test_prune_all_hides_an_insert_in_flight(self):
        r = shard.scenario('prune_all')
        self.assertEqual(r['later_searches_found'], [False, False, False])
        self.assertTrue(r['found_by_equal_filter'])     # an equal filter never consults the universe

    def test_watermark_keeps_it(self):
        self.assertEqual(shard.scenario('watermark')['later_searches_found'], [True, True, True])

    def test_reload_recovers_both_policies(self):
        for policy in ('prune_all', 'watermark'):
            self.assertTrue(shard.scenario(policy)['found_after_reload'], policy)

    def test_count_check_detects_the_loss(self):
        for policy, expected in (('prune_all', 1), ('watermark', 0)):
            s = shard.Shard(policy)
            doc_id = s.begin_insert()
            s.not_equal('status', 'closed')
            s.finish_insert(doc_id, {'status': 'open', 'case': 'CASE-5120'})
            self.assertEqual(missing_by_count(s, 'status', 'closed'), expected, policy)

    def test_failed_write_costs_one_lookup_per_search(self):
        r = shard.failed_write(searches=4)
        self.assertEqual(r['open_results_per_search'], [r['expected_open']] * 4)   # results stay correct
        self.assertEqual(r['extra_lookups'], 4)

    def test_dead_ids_below_watermark_are_pruned(self):
        s = shard.Shard('watermark')
        s.reload()
        s.universe.add(5_000_000)        # stale ID with no row, below a later watermark
        s.counter = s.watermark = 5_000_001
        s.not_equal('status', 'closed')
        self.assertNotIn(5_000_000, s.universe)


if __name__ == '__main__':
    unittest.main()
