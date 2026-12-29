"""Checks of the recorded runs and of repair.py; no package is needed. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from repair import repair

HERE = Path(__file__).parent
OLD, NEW = (json.loads((HERE / f"measured_{v}.json").read_text(encoding="utf-8")) for v in ("1.9.7", "1.9.8"))
USAGE = {"input_tokens": 120, "output_tokens": 30, "total_tokens": 150}


class MeasuredTest(unittest.TestCase):
    def test_token_counter(self):
        self.assertEqual(OLD["tokens"], {"before": 300, "after convert_to_messages": 0, "after messages_from_dict": 300})
        self.assertEqual(NEW["tokens"]["after convert_to_messages"], 300)

    def test_round_trip(self):
        self.assertEqual([k for k, v in OLD["round_trip"].items() if not v["equal"]], ["answer", "answer with an invalid tool call"])
        self.assertTrue(all(v["equal"] for v in NEW["round_trip"].values()))
        self.assertEqual((OLD["invalid tool calls after conversion"], NEW["invalid tool calls after conversion"]), (0, 1))

    def test_partial_usage_now_fails(self):
        self.assertNotIn("error", OLD["inputs"]["usage with only a total"])
        self.assertEqual(NEW["inputs"]["usage with only a total"]["error"], "ValidationError")

    def test_saved_messages_are_not_repaired(self):
        self.assertEqual(OLD["inputs"]["saved with nested usage"], NEW["inputs"]["saved with nested usage"])
        self.assertIsNone(NEW["inputs"]["saved with nested usage"]["usage_metadata"])

    def test_repair(self):
        saved = {"type": "ai", "content": "ok", "usage_metadata": None, "additional_kwargs": {"usage_metadata": USAGE, "case": "CASE-2001"}}
        fixed, action = repair(saved)
        self.assertEqual((action, fixed["usage_metadata"], fixed["additional_kwargs"]), ("moved", USAGE, {"case": "CASE-2001"}))
        self.assertIn("usage_metadata", saved["additional_kwargs"])
        self.assertEqual(repair(fixed)[1], "nothing to do")
        self.assertEqual(repair({"type": "ai", "additional_kwargs": {"usage_metadata": {"total_tokens": 150}}})[1], "skipped: incomplete usage")
        self.assertEqual(repair({"type": "human", "additional_kwargs": {"usage_metadata": USAGE}})[1], "nothing to do")


if __name__ == "__main__":
    unittest.main()
