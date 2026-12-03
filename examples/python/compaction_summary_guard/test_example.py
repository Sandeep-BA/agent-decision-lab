"""Author: Sandeep Belgavi. Expected decisions; the usable/unusable split mirrors the ADK Java 1.16.0 test cases."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FX = example.load_fixtures()


class Guard(unittest.TestCase):
    def test_expected_file(self):
        self.assertEqual(example.summary(), json.loads((HERE / "expected.json").read_text(encoding="utf-8")))

    def test_usable_split(self):
        kept = {"complete_stop", "absent_reason", "unspecified_reason", "omits_refund"}
        for name, resp in FX["responses"].items():
            self.assertEqual(example.usable(resp), name in kept, name)

    def test_unusable_summary_keeps_history(self):
        for name in ("max_tokens", "safety", "thought_only", "blank_text", "no_parts", "tool_call_only", "custom_reason"):
            view, decision = example.compact(FX["history"], FX["responses"][name])
            self.assertEqual(view, FX["history"], name)
            self.assertTrue(decision.startswith("kept history"), name)

    def test_required_facts_are_an_application_check(self):
        view, decision = example.compact(FX["history"], FX["responses"]["omits_refund"], FX["required_facts"])
        self.assertEqual(decision, "kept history: summary omits refund")
        view, decision = example.compact(FX["history"], FX["responses"]["complete_stop"], FX["required_facts"])
        self.assertEqual((decision, len(view), view[0]["compacted"]), ("compacted", 1, 4))

    def test_history_is_never_mutated(self):
        before = json.dumps(FX["history"])
        for resp in FX["responses"].values():
            example.compact(FX["history"], resp, FX["required_facts"])
        self.assertEqual(json.dumps(FX["history"]), before)


if __name__ == "__main__":
    unittest.main()
