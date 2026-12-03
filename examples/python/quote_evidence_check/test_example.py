"""Author: Sandeep Belgavi. Expected classifications for the quote checker (same cases as the article)."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
SRC = example.load_fixture()["sources"]["email-8204"]


class Quotes(unittest.TestCase):
    def test_expected_file(self):
        self.assertEqual(example.verify(example.load_fixture()),
                         json.loads((HERE / "expected.json").read_text(encoding="utf-8")))

    def test_article_cases(self):
        cases = {
            "the cover was torn": "exact",
            "the cover was torn-the spine is cracked too": "normalized",
            "I'd like a replacement rather than a refund": "normalized",
            "if the first edition is still in stock": "normalized",
            "I would like a refund": "not found",
            "the spine is cracked and the pages are loose": "fragments only",
        }
        for q, want in cases.items():
            self.assertEqual(example.check(q, SRC), want, q)

    def test_quote_is_checked_only_against_its_cited_source(self):
        rows = {(r["source"], r["text"]): r["result"] for r in example.verify(example.load_fixture())}
        self.assertEqual(rows[("policy-returns", "the cover was torn")], "not found")
        self.assertEqual(rows[("policy-shipping", "Replacements ship once stock is confirmed")], "no such source")

    def test_ellipsis_parts_must_be_in_order(self):
        self.assertEqual(example.check_with_ellipsis("The parcel arrived on Monday ... the first edition is still in stock", SRC), "normalized")
        self.assertEqual(example.check_with_ellipsis("the first edition is still in stock ... The parcel arrived on Monday", SRC), "out of order")

    def test_normalization_is_narrow(self):
        # Stop words and punctuation are not dropped, so a paraphrase cannot pass.
        self.assertEqual(example.check("I like a replacement rather than a refund", SRC), "fragments only")
        self.assertEqual(example.norm("m²"), "m2")  # NFKC folds superscripts: a documented risk for units


if __name__ == "__main__":
    unittest.main()
