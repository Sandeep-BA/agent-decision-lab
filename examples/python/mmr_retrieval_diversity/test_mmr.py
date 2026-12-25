"""Tests for mmr.py. Author: Sandeep Belgavi."""
import unittest

from mmr import CHUNKS, QUERY, coverage, mmr


class MmrTests(unittest.TestCase):
    def test_lambda_one_is_plain_similarity_ranking(self):
        picked, _ = mmr(QUERY, CHUNKS, k=3, lam=1.0)
        self.assertEqual(picked, ['refund-days-b', 'refund-days-a', 'refund-days-c'])
        self.assertEqual(coverage(picked), [0])

    def test_lambda_half_covers_three_topics_without_off_topic_chunks(self):
        picked, _ = mmr(QUERY, CHUNKS, k=3, lam=0.5)
        self.assertNotIn('shipping-hours', picked)
        self.assertEqual(coverage(picked), [0, 2, 3])

    def test_low_lambda_pulls_in_an_off_topic_chunk(self):
        for lam in (0.3, 0.0):
            self.assertIn('shipping-hours', mmr(QUERY, CHUNKS, k=3, lam=lam)[0], lam)

    def test_small_fetch_k_undoes_diversity(self):
        picked, _ = mmr(QUERY, CHUNKS, k=3, lam=0.5, fetch_k=3)
        self.assertEqual(coverage(picked), [0])

    def test_first_pick_is_always_the_most_relevant(self):
        for lam in (0.1, 0.5, 0.9):
            self.assertEqual(mmr(QUERY, CHUNKS, k=1, lam=lam)[0], ['refund-days-b'])

    def test_trace_scores_follow_the_formula(self):
        lam = 0.5
        for row in mmr(QUERY, CHUNKS, k=3, lam=lam)[1]:
            self.assertAlmostEqual(row['score'], lam * row['relevance'] - (1 - lam) * row['redundancy'], places=3)

    def test_rejects_lambda_out_of_range(self):
        with self.assertRaises(ValueError):
            mmr(QUERY, CHUNKS, lam=1.5)


if __name__ == '__main__':
    unittest.main()
