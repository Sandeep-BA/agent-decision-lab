"""Tests for batched calls with id matching and splitting. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from batching import CASES, ContentError, FakeModel, evaluate, match_answers, run
from demo import DESIGNS

HERE = Path(__file__).parent


class Batching(unittest.TestCase):
    def test_expected_output_matches(self):
        expected = json.loads((HERE / "expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual([evaluate(d, s, pc) for d, s, pc in DESIGNS], expected)

    def test_guide_table(self):
        rows = {(r["design"], r["batch_size"], r["per_customer"]): r for r in (evaluate(*d) for d in DESIGNS)}
        naive = rows[("retry_whole_by_position", 8, False)]
        self.assertEqual((naive["calls"], naive["tokens"], naive["correct"], naive["misattributed"], naive["healthy_lost"]),
                         (3, 6240, 6, 1, 8))
        bis = rows[("bisect", 8, False)]
        self.assertEqual((bis["calls"], bis["tokens"], bis["correct"], bis["review_queue"]), (9, 12160, 15, ["CASE-5111"]))
        per = rows[("per_item", 8, False)]
        self.assertEqual((per["calls"], per["tokens"], per["correct"]), (11, 12800, 15))
        single = rows[("retry_whole_by_position", 1, False)]
        self.assertEqual((single["calls"], single["tokens"], single["correct"]), (17, 16320, 15))
        grouped = rows[("bisect", 8, True)]
        self.assertEqual((grouped["calls"], grouped["tokens"], grouped["cross_customer_exposures"]), (10, 11680, 0))
        self.assertEqual(bis["cross_customer_exposures"], 128)

    def test_clean_batches_cost(self):
        r = evaluate("bisect", 8, poison=())
        self.assertEqual(r["correct"], 16)

    def test_match_answers_rejects_unknown_and_duplicate(self):
        batch = CASES[:2]
        with self.assertRaises(ValueError):
            match_answers(batch, [{"case_id": "CASE-9999", "label": "late"}])
        with self.assertRaises(ValueError):
            match_answers(batch, [{"case_id": "CASE-5101", "label": "a"}, {"case_id": "CASE-5101", "label": "b"}])
        answers, missing = match_answers(batch, [{"case_id": "CASE-5102", "label": "damaged"}])
        self.assertEqual((answers, missing), ({"CASE-5102": "damaged"}, ["CASE-5101"]))

    def test_case_dropped_even_alone_terminates(self):
        def always_drops(batch):
            return []
        review = []
        self.assertEqual(run(CASES[:1], always_drops, review, max_depth=2), {})
        self.assertEqual(review, ["CASE-5101"])

    def test_three_poison_cases_isolated(self):
        r = evaluate("bisect", 8, poison=("CASE-5111", "CASE-5103", "CASE-5114"))
        self.assertEqual(sorted(r["review_queue"]), ["CASE-5103", "CASE-5111", "CASE-5114"])
        self.assertEqual(r["correct"], 13)

    def test_fake_model_raises_content_error(self):
        with self.assertRaises(ContentError):
            FakeModel()(CASES[10:11])


if __name__ == "__main__":
    unittest.main()
