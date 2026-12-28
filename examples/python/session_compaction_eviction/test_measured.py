"""Tests read the two recorded runs; the package is not needed. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

OLD, NEW = (json.loads((Path(__file__).parent / f"measured_{v}.json").read_text(encoding="utf-8")) for v in ("0.29.0", "0.30.0"))
DIRECT, AUTO = "direct call, store keeps 4", "automatic after Runner.run, store keeps 4"


class CompactionTest(unittest.TestCase):
    def test_the_direct_call_sent_evicted_items_in_the_old_version(self):
        self.assertEqual(OLD[DIRECT]["evicted items sent"], ["question 1", "answer 1", "question 2", "answer 2"])

    def test_the_new_version_sends_the_stored_items(self):
        self.assertEqual(NEW[DIRECT]["sent items"], NEW[DIRECT]["store before"])
        self.assertEqual(NEW[DIRECT]["evicted items sent"], [])

    def test_automatic_compaction_was_not_affected(self):
        self.assertEqual(OLD[AUTO], NEW[AUTO])
        self.assertEqual(OLD[AUTO]["evicted items sent"], [])

    def test_a_masking_store(self):
        case = "direct call, store masks answers"
        self.assertIn("answer 4", OLD[case]["sent items"])
        self.assertNotIn("answer 4", OLD[case]["store before"])
        self.assertEqual(NEW[case]["compact requests"], 0)
        for doc in (OLD, NEW):
            for c in ("direct call from a new wrapper, store masks answers", "direct call from a new wrapper, store keeps 4"):
                self.assertEqual(doc[c]["sent items"], doc[c]["store before"])

    def test_the_response_id_path_sends_no_items(self):
        for doc in (OLD, NEW):
            r = doc["direct call with previous_response_id, store keeps 4"]
            self.assertEqual((r["sent items"], r["previous_response_id"]), (None, "resp_4"))


if __name__ == "__main__":
    unittest.main()
