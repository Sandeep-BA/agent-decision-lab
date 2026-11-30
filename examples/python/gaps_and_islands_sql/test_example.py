"""Tests for the gaps-and-islands example. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
import model
import sql

HERE = Path(__file__).resolve().parent


def sql_rows(p):
    rows = [(q, ts, model.day_of(ts, p['offset_min'])) for q, ts in model.events(p)]
    return rows, [tuple(r) for r in sql.islands(rows, p['method'], p['tolerance'], p['partition'])]


class IslandTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_sql_equals_model_across_a_parameter_sweep(self):
        for seed in range(1, 25):
            for method in model.METHODS:
                for partition in ('yes', 'no'):
                    p = dict(model.BASE, seed=seed, queues=1 + seed % 4, dup_rate=0.25, late_share=0.2,
                             offset_min=330 if seed % 2 else -300, method=method, partition=partition,
                             tolerance=(seed % 3) if method == 'lag' else 0)
                    rows, got = sql_rows(p)
                    mine = [(x['group'], x['start'], x['end'], x['active_days'], x['rows'])
                            for x in model.islands_from(model.assign(rows, method, p['tolerance'], partition))]
                    self.assertEqual(mine, got, (seed, method, partition))

    def test_row_number_over_duplicate_days_breaks_islands(self):
        self.assertEqual(model.run_preset('duplicates_row_number')['metrics']['correct'], 'no')
        for name in ('duplicates_dense_rank', 'duplicates_distinct'):
            self.assertEqual(model.run_preset(name)['metrics']['correct'], 'yes', name)

    def test_methods_agree_when_every_day_has_one_row(self):
        base = dict(model.BASE)
        keys = {m: [(r['start'], r['end']) for r in model.run(dict(base, method=m))['rows']] for m in model.METHODS}
        self.assertEqual(len({tuple(v) for v in keys.values()}), 1)

    def test_lag_with_zero_tolerance_equals_dense_rank_with_duplicates(self):
        for seed in range(1, 30):
            base = dict(model.BASE, seed=seed, queues=2, dup_rate=0.4, late_share=0.3, offset_min=330)
            spans = lambda m: [(r['group'], r['start'], r['end']) for r in model.run(dict(base, method=m))['rows']]
            self.assertEqual(spans('lag'), spans('dense_rank'), seed)

    def test_tolerance_merges_islands_split_by_one_missing_day(self):
        self.assertLess(model.run_preset('tolerance_one_day')['metrics']['islands_found'],
                        model.run_preset('one_row_per_day')['metrics']['islands_found'])

    def test_local_day_changes_the_islands(self):
        m = model.run_preset('local_day_offset')['metrics']
        self.assertGreater(m['rows_on_another_day_than_utc'], 0)
        self.assertNotEqual(m['reference_islands'], m['reference_islands_by_utc_day'])

    def test_missing_partition_mixes_queues(self):
        self.assertEqual(model.run_preset('two_queues_not_partitioned')['metrics']['correct'], 'no')
        self.assertEqual(model.run_preset('two_queues_partitioned')['metrics']['correct'], 'yes')

    def test_invoice_gaps(self):
        self.assertEqual(sql.missing_numbers([5, 6, 9, 10, 14]), [(7, 8), (11, 13)])
        self.assertEqual(sql.missing_numbers([1, 2, 3]), [])

    def test_invalid_inputs_are_rejected(self):
        for over in ({'tolerance': 1}, {'days': 3}, {'queues': 5}, {'p_active': 1.5}, {'method': 'rank'},
                     {'offset_min': 900}, {'partition': 'maybe'}, {'seed': -1}):
            with self.assertRaises(ValueError, msg=str(over)):
                model.run(dict(model.BASE, **over))


if __name__ == '__main__':
    unittest.main()
