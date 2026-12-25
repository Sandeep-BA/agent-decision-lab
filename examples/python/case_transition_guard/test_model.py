"""Tests for the case transition model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import model

HERE = Path(__file__).resolve().parent


class TransitionModelTest(unittest.TestCase):
    def verdicts(self, **inp):
        return [r['verdict'] for r in model.run(inp)['rows']]

    def test_prompt_only_applies_every_illegal_move(self):
        r = model.run({'layer': 'prompt_only'})
        self.assertEqual(r['illegal_applied'], 4)
        self.assertEqual(r['outcome'], 'illegal transition applied')

    def test_app_check_records_a_second_refund_after_a_concurrent_write(self):
        self.assertEqual(self.verdicts(layer='app_check')[4], 'illegal applied')
        self.assertEqual(self.verdicts(layer='app_check', concurrent='no')[4], 'legal applied')

    def test_foreign_key_trusts_a_forged_or_null_prev_status(self):
        v = self.verdicts(layer='db_fk', prev='model_supplied')
        self.assertEqual(v[2:4], ['illegal applied', 'illegal applied'])

    def test_deriving_prev_status_closes_the_forgery(self):
        for layer in ('db_fk_trigger', 'db_fk_trigger_guard'):
            self.assertEqual(self.verdicts(layer=layer)[1:4], ['illegal refused'] * 3)
        self.assertEqual(self.verdicts(layer='db_fk', prev='derived')[1:4], ['illegal refused'] * 3)

    def test_only_the_expected_state_guard_refuses_the_stale_close(self):
        self.assertEqual(self.verdicts(layer='db_fk_trigger')[5], 'applied on a stale read')
        self.assertEqual(self.verdicts(layer='db_fk_trigger_guard')[5], 'stale refused')
        r = model.run({'layer': 'db_fk_trigger_guard'})
        self.assertFalse(r['bad'])
        self.assertEqual((r['final_status'], r['version']), ('refunded', 3))

    def test_measured_postgres_rules(self):
        m = json.loads((HERE / 'measured_pg.json').read_text(encoding='utf-8'))['article1']
        self.assertTrue(m['illegal refund_pending->closed'].startswith('ERROR 23503'))
        self.assertEqual(m['forged prev_status (claims open->closed)'], 'UPDATE 1')
        self.assertTrue(m['trigger: forged prev open, refund_pending->closed'].startswith('ERROR 23503'))
        self.assertEqual(m['stale expected open (actual refund_pending)'], 'UPDATE 0')
        self.assertEqual(m['null prev_status bypasses the foreign key'], 'UPDATE 1')
        self.assertTrue(m['trigger: null prev, refund_pending->closed'].startswith('ERROR 23503'))
        self.assertTrue(m['trigger: same status again refunded->refunded'].startswith('ERROR 23503'))
        self.assertEqual(m['trigger: update without status column'], 'UPDATE 1')
        # which writer wins the race is not controlled; the guarded run must have one winner and one UPDATE 0
        guarded = m['race guarded (status+version)']
        self.assertEqual(sorted(v for k, v in guarded.items() if k != 'final'), ['rows=0', 'rows=1'])

    def test_vectors_match_the_model(self):
        for v in json.loads((HERE / 'vectors.json').read_text(encoding='utf-8')):
            r = model.run(v['input'])
            self.assertEqual([x['verdict'] for x in r['rows']], v['verdicts'], v['input'])
        self.assertEqual(len(json.loads((HERE / 'vectors.json').read_text(encoding='utf-8'))), 120)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            model.run({'layer': 'trust'})
        with self.assertRaises(ValueError):
            model.run({'steps': 7})
        with self.assertRaises(ValueError):
            model.run({'steps': True})


if __name__ == '__main__':
    unittest.main()
