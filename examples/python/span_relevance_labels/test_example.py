"""Tests for span-based relevance labels. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
import spans as S


class SpanLabelTest(unittest.TestCase):
    def setUp(self):
        self.labels = S.span_labels()
        self.frozen = S.id_labels(S.chunk(400, 0), self.labels)

    def test_every_answer_is_located_exactly(self):
        for l, (q, doc, answer) in zip(self.labels, S.QUESTIONS):
            self.assertEqual(S.DOCS[doc][l['start']:l['end']], answer)

    def test_on_the_original_chunking_ids_and_spans_agree(self):
        summary, per = S.evaluate(S.chunk(400, 0), self.labels, self.frozen)
        self.assertEqual(summary['by_frozen_ids'], summary['by_span_contains'])
        self.assertTrue(all(p['frozen_ids'] == p['span_contains'] for p in per))

    def test_after_rechunking_frozen_ids_both_miss_and_falsely_hit(self):
        summary, per = S.evaluate(S.chunk(200, 40), self.labels, self.frozen)
        self.assertEqual((summary['by_frozen_ids'], summary['by_span_contains']), ('3/8', '5/8'))
        false_hits = [p['question'] for p in per if p['frozen_ids'] and not p['span_contains']]
        missed = [p['question'] for p in per if p['span_contains'] and not p['frozen_ids']]
        self.assertIn('What happens to a parcel nobody collects?', false_hits)
        self.assertIn('How long do refunds take to reach my card?', missed)

    def test_the_relevance_rule_must_be_chosen_for_small_chunks(self):
        summary, _ = S.evaluate(S.chunk(120, 0), self.labels, self.frozen)
        self.assertEqual((summary['by_span_contains'], summary['by_span_half_overlap']), ('2/8', '8/8'))

    def test_chunker_validation(self):
        with self.assertRaises(ValueError):
            S.chunk(100, 100)

    def test_expected_output(self):
        out = subprocess.run([sys.executable, 'example.py'], capture_output=True, text=True, cwd=Path(__file__).parent, check=True).stdout
        self.assertEqual(json.loads(out), json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
