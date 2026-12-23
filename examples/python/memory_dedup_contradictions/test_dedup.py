"""Tests for measure.py and slots.py. Author: Sandeep Belgavi. Run: python -m unittest -v

They read the recorded vectors in embeddings.json; no embedding server is needed.
"""
import unittest

from measure import MODELS, scores, table, vectors
from pairs import PAIRS
from slots import SLOTS, Memory, replay


class Threshold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        vec = vectors()
        cls.rows = {m: scores(m, vec) for m in MODELS}

    def test_twelve_of_each_kind(self):
        self.assertEqual([k for *_, k in PAIRS].count('same'), 12)
        self.assertEqual([k for *_, k in PAIRS].count('changed'), 12)

    def test_no_threshold_separates_the_two_kinds(self):
        for m, rows in self.rows.items():
            lowest_same = min(s for s, k, *_ in rows if k == 'same')
            highest_changed = max(s for s, k, *_ in rows if k == 'changed')
            self.assertGreater(highest_changed, lowest_same, m)

    def test_recorded_table(self):
        self.assertEqual(table(self.rows['nomic-embed-text']), [(0.80, 12, 0), (0.85, 11, 0), (0.90, 11, 2), (0.95, 4, 6)])
        self.assertEqual(table(self.rows['all-minilm']), [(0.80, 11, 0), (0.85, 9, 1), (0.90, 6, 3), (0.95, 4, 9)])
        self.assertEqual(table(self.rows['nomic-embed-text, clustering prefix']), [(0.80, 12, 0), (0.85, 12, 0), (0.90, 12, 0), (0.95, 11, 1)])

    def test_case_id_swap_scores_highest(self):
        for m in ('nomic-embed-text', 'all-minilm'):
            top = max(self.rows[m])
            self.assertEqual((top[1], top[2]), ('changed', 'Geetha opened CASE-9531 about a late delivery.'), m)


class Slots(unittest.TestCase):
    def test_every_sentence_has_slots(self):
        self.assertEqual({t for p in PAIRS for t in p[:2]}, set(SLOTS))

    def test_restated_facts_are_not_stored_twice_and_changed_facts_supersede(self):
        rows = replay()
        self.assertEqual([a for k, a, _ in rows if k == 'same'], ['restated'] * 12)
        self.assertEqual(sorted(a for k, a, _ in rows if k == 'changed'), ['stored'] + ['superseded'] * 11)
        for kind, action, kept in rows:
            self.assertEqual(kept, 1 if action == 'restated' else 2)

    def test_case_ids_are_different_subjects(self):
        m = Memory()
        m.remember('Geetha opened CASE-9531 about a late delivery.', 1)
        self.assertEqual(m.remember('Geetha opened CASE-9513 about a late delivery.', 2), 'stored')

    def test_history_keeps_the_old_value_and_its_period(self):
        m = Memory()
        m.remember('Hansini is allowed a return window of 30 days.', 1)
        m.remember('Hansini is allowed a return window of 60 days.', 5)
        self.assertEqual(m.value('Hansini', 'return window days'), '60')
        self.assertEqual(m.history, [('Hansini', 'return window days', '30', 'Hansini is allowed a return window of 30 days.', 1, 5)])


if __name__ == '__main__':
    unittest.main()
