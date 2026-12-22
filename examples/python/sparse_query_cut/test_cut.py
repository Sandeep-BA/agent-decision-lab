"""Tests for the sparse query cut. Author: Sandeep Belgavi."""
import random
import unittest

from cut import bound, corpus, cut, evaluate, index, queries, search, stream


class CutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = corpus()
        cls.post = index(cls.docs)

    def test_stream_is_mulberry32(self):
        r = stream(22)
        self.assertEqual([next(r) for _ in range(3)], EXPECTED_STREAM)

    def test_measured_recall(self):
        got = {(half, keep): round(evaluate(self.docs, queries(half=half), keep)["recall"], 3) for half in (4, 8, 0) for keep in (4, 16)}
        self.assertEqual(got, {(4, 4): .745, (4, 16): .97, (8, 4): .487, (8, 16): .87, (0, 4): .098, (0, 16): .595})

    def test_search_equals_brute_force(self):
        for q in queries(count=5):
            scores = [(i, sum(w * d.get(t, 0) for t, w in q.items())) for i, d in enumerate(self.docs)]
            want = sorted((x for x in scores if x[1]), key=lambda x: (-x[1], x[0]))[:10]
            self.assertEqual(search(self.post, q, 10)[0], want)

    def test_keeping_everything_changes_nothing(self):
        r = evaluate(self.docs, queries(), 30)
        self.assertEqual((r["recall"], r["postings_cut"]), (1.0, r["postings_full"]))

    def test_cut_uses_absolute_weight(self):
        self.assertEqual(cut({5: 1, 6: -9, 7: 3, 8: 3}, 2), {6: -9, 7: 3})

    def test_bound_is_never_exceeded(self):
        rng = random.Random(22)
        for q in queries(count=10):
            small = cut(q, rng.choice((4, 8, 16)))
            limit = bound(self.post, q, small)
            for d in self.docs:
                self.assertLessEqual(sum(w * d.get(t, 0) for t, w in q.items() if t not in small), limit)


# From the usual JavaScript mulberry32 with seed 22.
EXPECTED_STREAM = [2670904150, 1016757190, 967140440]

if __name__ == "__main__":
    unittest.main()
