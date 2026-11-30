"""Author: Sandeep Belgavi. Copies crowd the top-k; dedup and MMR recover slots in different ways."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FX = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))
C, Q, K, NEED = FX["chunks"], FX["query"], FX["k"], FX["facts_needed"]


class NearDuplicates(unittest.TestCase):
    def test_expected_file(self):
        exp = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
        self.assertEqual(example.evaluate(C, Q, K, NEED), exp["plain"])
        self.assertEqual(example.evaluate(C, Q, K, NEED, mode="mmr", lam=0.5), exp["mmr_lambda_0.5"])
        self.assertEqual(example.evaluate(example.dedup(C), Q, K, NEED), exp["dedup_then_plain"])

    def test_copies_fill_the_plain_top_k(self):
        r = example.evaluate(C, Q, K, NEED)
        self.assertEqual((r["facts_covered"], r["slots_spent_on_copies"]), (1, 4))

    def test_per_document_cap_does_not_help_when_copies_live_in_different_documents(self):
        self.assertEqual(example.evaluate(C, Q, K, NEED, per_doc=1)["slots_spent_on_copies"], 4)

    def test_one_edited_sentence_escapes_a_0_8_shingle_threshold(self):
        self.assertEqual(example.jaccard(example.shingles(C[0]["text"]), example.shingles(C[1]["text"])), 0.75)
        self.assertEqual({t: len(example.dedup(C, t)) for t in (0.9, 0.8, 0.6)}, {0.9: 11, 0.8: 8, 0.6: 7})

    def test_mmr_trades_relevance_for_coverage_by_lambda(self):
        self.assertEqual(example.evaluate(C, Q, K, NEED, mode="mmr", lam=0.5)["facts_covered"], 4)
        self.assertEqual(example.evaluate(C, Q, K, NEED, mode="mmr", lam=0.9)["slots_spent_on_copies"], 3)

    def test_bad_mode(self):
        with self.assertRaises(ValueError):
            example.Index(C).search(Q, K, mode="hybrid")


if __name__ == "__main__":
    unittest.main()
