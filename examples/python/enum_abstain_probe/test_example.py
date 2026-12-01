"""Author: Sandeep Belgavi. Offline checks of the recorded Ollama 0.40.18 run; set RUN_OLLAMA=1 for a live smoke test."""
import json
import os
import unittest
from pathlib import Path

import example

REC = json.loads((Path(__file__).parent / "recorded" / "ollama-0.40.18.json").read_text(encoding="utf-8"))["runs"]


def s(key):
    r = example.summarize(REC[key])
    return (r["in_domain_correct"], r["out_of_domain_forced"], r["out_of_domain_abstained"])


class EnumAbstain(unittest.TestCase):
    def test_closed_enum_routes_every_off_topic_message(self):
        self.assertEqual(s("qwen2.5:0.5b-instruct | closed"), (3, 12, 0))
        self.assertEqual(s("qwen2.5:1.5b | closed"), (9, 12, 0))

    def test_abstain_value_helps_only_partly_and_depends_on_order(self):
        self.assertEqual(s("qwen2.5:0.5b-instruct | with_abstain"), (3, 12, 0))
        self.assertEqual(s("qwen2.5:1.5b | with_abstain"), (8, 8, 4))
        self.assertEqual(s("qwen2.5:1.5b | reversed_with_abstain_last"), (6, 7, 5))
        self.assertEqual(s("qwen2.5:1.5b | abstain_first"), (10, 6, 6))

    def test_recorded_labels_are_always_legal(self):
        for key, run in REC.items():
            for p in run["in_domain"] + run["out_of_domain"]:
                self.assertIn(p, run["labels"], key)

    def test_schema_lists_labels_in_the_given_order(self):
        self.assertEqual(example.schema(["b", "a"])["properties"]["label"]["enum"], ["b", "a"])

    @unittest.skipUnless(os.environ.get("RUN_OLLAMA") == "1", "set RUN_OLLAMA=1 with a local Ollama server")
    def test_live_label_is_legal(self):
        host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
        label = example.classify(host, "qwen2.5:1.5b", "Is the store open on public holidays?", example.VARIANTS["with_abstain"])
        self.assertIn(label, example.VARIANTS["with_abstain"])


if __name__ == "__main__":
    unittest.main()
