"""Author: Sandeep Belgavi. Tests for version-aware retrieval on the synthetic policy corpus."""
import json
import unittest
from datetime import date
from pathlib import Path

from example import evaluate, load, retrieve, valid_on

CHUNKS, QUESTIONS, TODAY = load()


class SupersessionTest(unittest.TestCase):
    def test_similarity_alone_prefers_old_wording(self):
        r = evaluate(CHUNKS, QUESTIONS, 'similarity', TODAY)
        self.assertEqual((r['correct'], r['wrong_version']), (3, 5))
        self.assertEqual(retrieve(CHUNKS, 'Is return shipping free?', 'similarity', TODAY)[0]['id'], 'returns@v1')

    def test_demotion_is_not_enough(self):
        r = evaluate(CHUNKS, QUESTIONS, 'demote_superseded', TODAY)
        self.assertEqual(r['correct'], 4)
        self.assertIn('shipping@v2', [x['retrieved'] for x in r['rows']])

    def test_current_filter_fixes_current_questions_but_not_as_of(self):
        r = evaluate(CHUNKS, QUESTIONS, 'current_only', TODAY)
        self.assertEqual(r['correct'], 6)
        wrong = {x['question'] for x in r['rows'] if not x['correct']}
        self.assertEqual(wrong, {'Q7', 'Q8'})

    def test_as_of_filter_answers_all(self):
        self.assertEqual(evaluate(CHUNKS, QUESTIONS, 'as_of', TODAY)['correct'], 8)

    def test_validity_interval_is_half_open(self):
        v1 = next(c for c in CHUNKS if c['id'] == 'returns@v1')
        v2 = next(c for c in CHUNKS if c['id'] == 'returns@v2')
        self.assertTrue(valid_on(v1, date(2026, 5, 31)))
        self.assertFalse(valid_on(v1, date(2026, 6, 1)))
        self.assertTrue(valid_on(v2, date(2026, 6, 1)))

    def test_exactly_one_version_valid_per_document_per_day(self):
        for day in (date(2025, 1, 1), date(2025, 9, 1), date(2026, 6, 1), date(2026, 10, 15), TODAY):
            for doc in {c['doc'] for c in CHUNKS}:
                valid = [c for c in CHUNKS if c['doc'] == doc and valid_on(c, day)]
                if date.fromisoformat(min(c['valid_from'] for c in CHUNKS if c['doc'] == doc)) <= day:
                    self.assertEqual(len(valid), 1, (doc, day))

    def test_unknown_strategy_rejected(self):
        with self.assertRaises(ValueError):
            retrieve(CHUNKS, 'x', 'newest', TODAY)

    def test_recorded_report(self):
        expected = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        for s, v in expected.items():
            r = evaluate(CHUNKS, QUESTIONS, s, TODAY)
            self.assertEqual({k: r[k] for k in v}, v)


if __name__ == '__main__':
    unittest.main()
