"""Offline tests: the queue model agrees with the recorded PostgreSQL 18.4 probe. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import model, example

HERE = Path(__file__).parent
REC = json.loads((HERE / 'recorded_pg18.4.json').read_text(encoding='utf-8'))


def claims(r):
    return [(row['worker'], row['job']) for row in r['rows'] if row['action'].startswith('claim')]


class T(unittest.TestCase):
    def test_plain_waits_then_gets_next_row(self):
        r = model.preset('plainwait')
        self.assertTrue(REC['plain_for_update']['b_blocked_after_1s'])
        self.assertEqual(REC['plain_for_update']['b_rows_after_a_commits'], [2])
        self.assertIn(('B', 2), claims(r))
        self.assertEqual(r['metrics']['wait_ms'], 900)

    def test_skip_locked_matches_probe(self):
        r = model.preset('skip')
        got = dict((w, j) for w, j in claims(r))
        rec = REC['skip_locked']
        self.assertEqual([got['A'], got['B'], got['C']], rec['a'] + rec['b'] + rec['c'])
        self.assertEqual(got['D'], '-'); self.assertEqual(rec['d_when_all_locked'], [])

    def test_killed_transaction_frees_row(self):
        self.assertEqual(REC['tx_claim_worker_killed']['b_after_kill'], [1])
        self.assertIn(('B', 1), claims(model.preset('txcrash')))

    def test_lease_blind_and_guarded(self):
        lc = REC['lease_claim']
        self.assertEqual((lc['w2_third_before_expiry'], lc['w2_after_expiry'][0][:2]), ([], [1, 2]))
        self.assertEqual((lc['w1_blind_finish_rows'], lc['w1_guarded_finish_rows']), (1, 0))
        blind, guarded = model.preset('leaseblind')['metrics'], model.preset('leaseguarded')['metrics']
        self.assertEqual((blind['rejected_finishes'], guarded['rejected_finishes']), (0, 1))
        self.assertEqual((blind['processed_twice'], guarded['processed_twice']), (1, 1))

    def test_poison_and_order(self):
        self.assertEqual(model.preset('poison')['metrics']['dead'], 1)
        self.assertEqual(model.preset('order')['metrics']['completion_order'], '2 3 4 5 1 6')
        self.assertEqual(REC['completion_order'][:3], [2, 3, 4])

    def test_plan_uses_partial_index(self):
        self.assertIn('LockRows', ' '.join(REC['plan']))
        self.assertIn('jobs_claimable', ' '.join(REC['plan']))

    def test_rejects_bad_input(self):
        for bad in ['', '0 A fly', 'x A claim', '0 A done']:
            with self.assertRaises(ValueError):
                model.run('skip', 2, 1000, 3, 'guarded', bad)
        with self.assertRaises(ValueError):
            model.run('skip', 2, 1000, 3, 'guarded', '0 A claim\n1 A claim')

    def test_expected_json(self):
        self.assertEqual(example.summary(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
