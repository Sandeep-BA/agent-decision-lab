"""Author: Sandeep Belgavi. Expected outcomes of the pooling-bias model (same figures as the article and lab)."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FIX = example.load_fixtures()


def m(name, **over):
    return example.run(dict(FIX[name], **over))["metrics"]


class Metrics(unittest.TestCase):
    RUN = {"q1": ["d1", "d2", "d3", "d4"]}

    def test_judged_at_k_counts_any_judgment(self):
        qrels = {"q1": {"d1": 1, "d3": 0}}
        self.assertEqual(example.judged_at_k(self.RUN, qrels, k=4), 0.5)

    def test_unjudged_counts_as_not_relevant(self):
        qrels = {"q1": {"d3": 1, "d4": 1}}
        self.assertEqual(example.precision_at_k(self.RUN, qrels, k=2), 0.0)

    def test_condensed_moves_lower_judged_documents_up(self):
        qrels = {"q1": {"d3": 1, "d4": 1}}
        self.assertEqual(example.precision_at_k(self.RUN, qrels, k=2, condensed=True), 1.0)

    def test_empty_run(self):
        self.assertEqual((example.judged_at_k({}, {}), example.precision_at_k({}, {})), (0.0, 0.0))


class PoolBias(unittest.TestCase):
    def test_expected_file_matches_model(self):
        self.assertEqual(example.summary(), json.loads((HERE / "expected.json").read_text(encoding="utf-8")))

    def test_article_table(self):
        # (measured A, measured B, judged share of B top 10, queries reversed)
        self.assertEqual(m("oldpool")["trueB"], "36.6%")
        for name, want in {"oldpool": ("29.0%", "13.4%", "13.4%", 18),
                           "condensed": ("29.0%", "23.4%", "13.4%", 8),
                           "bothpooled": ("29.0%", "36.6%", "100.0%", 0)}.items():
            r = m(name)
            self.assertEqual((r["measuredA"], r["measuredB"], r["judgedAtTenB"], r["queriesFlipped"]), want, name)

    def test_shallow_pool_understates_both(self):
        r = m("shallow")
        self.assertEqual((r["measuredA"], r["measuredB"]), ("11.6%", "12.0%"))

    def test_condensing_does_not_judge_anything_new(self):
        old, cond = m("oldpool"), m("condensed")
        self.assertEqual(cond["hiddenHitsB"], old["hiddenHitsB"])
        self.assertLess(cond["scoreDeltaHitsB"], old["scoreDeltaHitsB"])

    def test_pooling_both_systems_removes_the_bias(self):
        for over in ({}, {"hitsB": 8}, {"sharedPct": 0}, {"relevant": 20}):
            r = m("bothpooled", **over)
            self.assertEqual((r["measuredB"], r["hiddenHitsB"], r["queriesFlipped"]), (r["trueB"], 0, 0), over)

    def test_invalid_inputs_are_rejected(self):
        for bad in ({"pool": "C"}, {"scoring": "x"}, {"hitsA": 9}, {"depth": 0}, {"queries": 0}, {"sharedPct": 101}):
            with self.assertRaises(ValueError, msg=bad):
                m("oldpool", **bad)


if __name__ == "__main__":
    unittest.main()
