"""Tests for the chunked-guard model. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import model


class GuardTests(unittest.TestCase):
    def m(self, name, **over):
        c = model.config(name)
        c.update(over)
        return model.run(c)['metrics']

    def test_any_chunk_rule_compounds(self):
        m = self.m('noisy_guard_512_any')
        self.assertLess(m['chunk_false_positive_pct'], 10)
        self.assertGreater(m['stage1_doc_fpr_pct'], 60)
        self.assertAlmostEqual(m['stage1_doc_fpr_pct'], m['independence_estimate_doc_fpr_pct'], delta=5)

    def test_flagged_injected_documents_are_mostly_flagged_for_benign_text(self):
        m = self.m('noisy_guard_512_any')
        self.assertLess(m['payload_chunk_fired_pct'], 5)
        self.assertGreater(m['injected_flagged_only_by_benign_chunks'], 30)

    def test_bigger_chunks_trade_false_positives_for_dilution(self):
        a, b = self.m('noisy_guard_512_any'), self.m('noisy_guard_2048_any')
        self.assertLess(b['stage1_doc_fpr_pct'], a['stage1_doc_fpr_pct'])
        self.assertLess(b['median_payload_chunk_score'], a['median_payload_chunk_score'])

    def test_second_stage(self):
        m = self.m('noisy_guard_second_stage')
        self.assertLess(m['final_doc_fpr_pct'], 1)
        self.assertEqual(m['stage2_calls'], 233)

    def test_document_length_moves_the_rate(self):
        self.assertLess(self.m('short_documents')['stage1_doc_fpr_pct'], self.m('noisy_guard_512_any')['stage1_doc_fpr_pct'])

    def test_without_dilution_every_payload_fires(self):
        self.assertEqual(self.m('quiet_guard_no_dilution')['payload_chunk_fired_pct'], 100)

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.m('noisy_guard_512_any', threshold=0)
        with self.assertRaises(ValueError):
            self.m('noisy_guard_512_any', n_injected=400, n_benign=300)

    def test_matches_expected(self):
        e = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        self.assertEqual(json.loads(json.dumps({n: model.run_preset(n)['metrics'] for n in model.PRESETS})), e)


if __name__ == '__main__':
    unittest.main()
