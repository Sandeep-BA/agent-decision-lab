"""Author: Sandeep Belgavi. Expected outcomes for the FTS5 probe (article table) and the lab model (lab guide)."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FIX = example.load_fixtures()


class FtsProbe(unittest.TestCase):
    def setUp(self):
        self.p = example.probe()

    def test_default_tokenizer_misses_camel_case(self):
        self.assertEqual(self.p["A unicode61, raw text"]["refund"], ["notes.md"])
        self.assertEqual(self.p["A unicode61, raw text"]["gift card"], [])

    def test_keeping_underscore_hides_snake_case_words(self):
        self.assertEqual(self.p["B unicode61 tokenchars _"]["case"], [])

    def test_split_only_loses_exact_lowercase_identifier(self):
        self.assertEqual(self.p["C split identifiers only"]["issuerefund"], [])

    def test_dual_index_finds_everything(self):
        d = self.p["D original plus split, query either form"]
        self.assertEqual(d["refund"], ["gift.py", "notes.md", "refunds.py"])
        self.assertTrue(all(d[q] for q in example.QUERIES))

    def test_expected_file(self):
        exp = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
        self.assertEqual(self.p, exp["probe"])
        self.assertEqual({k: example.search(v) for k, v in FIX.items()}, exp["model"])


class LabModel(unittest.TestCase):
    def test_lab_guide_figures(self):
        want = {"rawcamel": (3, 6, "50.0%"), "split": (6, 6, "100.0%"), "exactid": (0, 1, "0.0%"), "dual": (1, 1, "100.0%"),
                "acronym": (1, 2, "50.0%"), "acronym_split": (2, 2, "100.0%"), "snake": (0, 2, "0.0%"), "snake_raw": (2, 2, "100.0%")}
        for name, (found, total, recall) in want.items():
            r = example.search(FIX[name])
            self.assertEqual((r["relevantFound"], r["relevantTotal"], r["recall"]), (found, total, recall), name)

    def test_dual_never_loses_a_raw_or_split_match(self):
        for q in ("refund", "issueRefund", "issuerefund", "open_return_case", "case", "gift card", "http client", "v2RefundTotal"):
            base = dict(FIX["dual"], query=q)
            dual = set(example.search(base)["returned"])
            for mode in ("raw", "split"):
                self.assertLessEqual(set(example.search(dict(base, mode=mode))["returned"]), dual, (q, mode))

    def test_splitting_rules(self):
        self.assertEqual(example.split_ids("GiftCardRefundPolicy", "keep", "keep"), "Gift Card Refund Policy")
        self.assertEqual(example.split_ids("HTTPClient", "split", "keep"), "HTTP Client")
        self.assertEqual(example.split_ids("v2RefundTotal", "keep", "split"), "v 2 Refund Total")

    def test_invalid_inputs(self):
        for bad in ({"query": ""}, {"mode": "stem"}, {"match": "near"}, {"acronyms": "drop"}, {"minLen": 0}, {"topK": 9}):
            with self.assertRaises(ValueError):
                example.search(dict(FIX["split"], **bad))


if __name__ == "__main__":
    unittest.main()
