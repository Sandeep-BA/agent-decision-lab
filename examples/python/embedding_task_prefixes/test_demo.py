"""Recorded results and the recipe check. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
from corpus import DOCS, DISTRACT, QUERIES
from metrics import hit_at_1, mrr
from recipe import EMBED_RECIPE, embed_document, embed_query

REC = json.loads(Path(__file__).with_name("recorded-output.json").read_text())


class RecordedTests(unittest.TestCase):
    def test_metrics_recompute(self):
        for block in (REC["twelve_passages"], REC["twenty_four_passages"]):
            for r in block.values():
                self.assertEqual(hit_at_1(r["ranks"]), r["hit_at_1"])
                self.assertAlmostEqual(mrr(r["ranks"]), r["mrr"], places=4)

    def test_half_migrated_index_depends_on_which_half(self):
        b = REC["twenty_four_passages"]
        self.assertEqual((b["mixed_gold_unprefixed"]["hit_at_1"], b["mixed_gold_prefixed"]["hit_at_1"]), (11, 9))

    def test_shift_is_comparable_to_margin(self):
        self.assertGreater(abs(REC["score_shift"]["min"]), 0.1)
        self.assertAlmostEqual(REC["twelve_passages"]["both_prefixed"]["mean_margin"], 0.1028, places=4)

    def test_corpus_shape(self):
        self.assertEqual((len(DOCS), len(DISTRACT), len(QUERIES)), (12, 12, 12))
        self.assertTrue(all(gold in DOCS for _, gold in QUERIES))


class RecipeTests(unittest.TestCase):
    def test_prefixes_applied(self):
        seen = []
        embed_document("Gift cards do not expire.", seen.append)
        embed_query("do gift cards run out", seen.append, dict(EMBED_RECIPE))
        self.assertEqual(seen, ["search_document: Gift cards do not expire.", "search_query: do gift cards run out"])

    def test_mismatched_index_refused(self):
        old = dict(EMBED_RECIPE, document_prefix="")
        with self.assertRaises(RuntimeError):
            embed_query("do gift cards run out", lambda t: t, old)


if __name__ == "__main__":
    unittest.main()
