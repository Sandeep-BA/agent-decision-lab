"""Tests for the remote-write shard assignment model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import shard_keys as sk


class ShardKeyTests(unittest.TestCase):
    def test_recorded_output(self):
        recorded = json.loads(Path(__file__).with_name('expected_output.json').read_text(encoding='utf-8'))
        fresh = {'series': 28400, 'shards': sk.SHARDS, 'max_samples_per_send': sk.MAX_SAMPLES_PER_SEND,
                 'by_reference': sk.summary(sk.assign(sk.fixture(), False)),
                 'shard_by_labels': sk.summary(sk.assign(sk.fixture(), True))}
        self.assertEqual(json.loads(json.dumps(fresh)), recorded)

    def test_small_target_stays_on_one_shard(self):
        assigned = sk.assign(sk.fixture(), True)
        shards = {s for s, inst in assigned if inst == 'helpdesk-07:9100'}
        self.assertEqual(len(shards), 1)

    def test_large_target_stripes_in_full_buckets(self):
        model = sk.ShardByLabels(['job', 'instance'], bucket_size=2000)
        keys = [model.key(i, {'job': 'federate', 'instance': 'federate:9100'}) for i in range(12000)]
        counts = {}
        for k in keys:
            counts[k] = counts.get(k, 0) + 1
        self.assertEqual(sorted(counts.values()), [2000] * 6)
        start = min(counts)
        self.assertEqual(sorted(counts), [start + i for i in range(6)])   # consecutive buckets

    def test_series_without_labels_falls_back_to_reference(self):
        model = sk.ShardByLabels(['job', 'instance'])
        self.assertEqual(model.key(4242, {'__name__': 'up'}), 4242)

    def test_partial_labels_group_by_present_ones(self):
        model = sk.ShardByLabels(['job', 'instance'])
        a = model.key(1, {'job': 'helpdesk'})
        b = model.key(2, {'job': 'helpdesk'})
        self.assertEqual(a, b)
        self.assertNotEqual(a, model.key(3, {'job': 'helpdesk', 'instance': 'x:1'}))

    def test_each_series_has_exactly_one_shard(self):
        series = sk.fixture()
        self.assertEqual(len(sk.assign(series, True)), len(series))


if __name__ == '__main__':
    unittest.main()
