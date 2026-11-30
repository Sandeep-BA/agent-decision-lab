"""Author: Sandeep Belgavi. Stop-reason handling must never parse a cut-off object."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FX = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))
CASES = {c["name"]: c for c in FX["cases"]}


def run(name):
    c = CASES[name]
    return example.decide(c["provider"], c["response"], c["budget"], c["cap"], c.get("expected_items"))


class StopReason(unittest.TestCase):
    def test_expected_file(self):
        exp = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
        for name in CASES:
            self.assertEqual(run(name), exp[name], name)

    def test_every_provider_shape_detects_the_output_limit(self):
        for name in ("openai_chat_length", "openai_responses_incomplete", "gemini_max_tokens", "ollama_recorded_40_tokens"):
            self.assertEqual(run(name)["action"], "retry", name)

    def test_truncated_text_never_parses(self):
        for c in FX["cases"]:
            limit, text = example.stop_info(c["provider"], c["response"])
            if limit:
                with self.assertRaises(ValueError):
                    json.loads(text)

    def test_context_window_stop_is_not_retried_with_more_output(self):
        self.assertEqual(run("anthropic_context_window")["action"], "split")

    def test_complete_but_short_output_is_caught_by_the_schema_check(self):
        self.assertEqual(run("openai_chat_stop_but_short")["action"], "fail")

    def test_naive_repair_returns_valid_json_with_missing_lines(self):
        data = json.loads(example.naive_repair(FX["truncated_text"]))
        self.assertEqual(len(data["lines"]), 3)

    def test_recorded_ollama_run(self):
        runs = json.loads((HERE / "measured-ollama.json").read_text(encoding="utf-8"))["runs"]
        self.assertEqual([(r["budget"], r["stop"], r["parses"]) for r in runs],
                         [(40, "length", False), (40, "length", False), (600, "stop", True), (600, "stop", True)])

    def test_unknown_provider(self):
        with self.assertRaises(ValueError):
            example.stop_info("other", {})


if __name__ == "__main__":
    unittest.main()
