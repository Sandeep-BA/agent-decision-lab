"""Tests for the negation companion; no model is called. Author: Sandeep Belgavi."""
import json
import unittest

import polarity as p


class PolarityTest(unittest.TestCase):
    def setUp(self):
        self.s = p.summary(json.loads((p.HERE / "measured_ollama.json").read_text(encoding="utf-8")))

    def test_recorded_nomic_run(self):
        r = self.s["nomic-embed-text"]
        self.assertEqual((r["opposite"], r["opposite closer than paraphrase"], r["both in the top two"]), ([0.975, 0.992], 8, [8, 8]))
        self.assertEqual((r["can-query puts the right one first"], r["cannot-query puts the right one first"]), (5, 8))

    def test_recorded_minilm_run(self):
        r = self.s["all-minilm"]
        self.assertEqual((r["opposite closer than paraphrase"], r["both in the top two"]), (3, [7, 7]))

    def test_no_threshold_keeps_paraphrases_and_drops_opposites(self):
        for r in self.s.values():
            self.assertGreater(r["opposite"][1], r["paraphrase"][0])

    def test_answers_come_from_the_field(self):
        self.assertEqual(p.answer("signed copies", "refund")[0], "no")
        self.assertEqual(p.answer("boxed sets", "refund")[0], "yes")
        self.assertEqual(p.answer("atlases", "refund"), ("unknown", []))
        both = p.RULES + [{"item": "signed copies", "action": "refund", "allowed": True, "text": "Signed copies can be refunded."}]
        self.assertEqual(p.answer("signed copies", "refund", both)[0], "conflict")

    def test_listing_is_a_filter(self):
        self.assertEqual(p.listing("refund", False), ["magazines", "signed copies"])


if __name__ == "__main__":
    unittest.main()
