"""Tests for the system prompt companion; no model is called. Author: Sandeep Belgavi."""
import json
import unittest

import prompt_check as p


class PromptCheckTest(unittest.TestCase):
    def setUp(self):
        self.t = p.table(json.loads((p.HERE / "measured_ollama.json").read_text(encoding="utf-8")))

    def test_qwen_adds_a_default_only_when_the_message_is_missing(self):
        for m in ("qwen2.5:1.5b", "qwen2.5:0.5b-instruct"):
            c = self.t[m]
            self.assertEqual((c["no system message"], c["empty system message"], c["default text sent explicitly"]), (38, 17, 38))
            self.assertEqual(c["generate, system empty"], 38)
            self.assertIn("about 21 tokens", p.verdict(c))

    def test_late_system_message_keeps_the_default(self):
        c = self.t["qwen2.5:1.5b"]
        self.assertGreater(c["system message after user"], c["own system message"])

    def test_llama_gives_the_same_count(self):
        c = self.t["llama3.2:latest"]
        self.assertEqual((c["no system message"], c["empty system message"]), (34, 34))
        self.assertIn("same count", p.verdict(c))

    def test_builder_requires_one_system_message(self):
        user = [{"role": "user", "content": "Hello"}]
        self.assertEqual([m["role"] for m in p.with_system(user, "You help Belgavi's Book Store.")], ["system", "user"])
        with self.assertRaises(ValueError):
            p.with_system(user, "  ")
        with self.assertRaises(ValueError):
            p.with_system([{"role": "system", "content": "x"}] + user, "y")


if __name__ == "__main__":
    unittest.main()
