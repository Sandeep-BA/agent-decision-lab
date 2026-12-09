"""Tests for the tool-input leak model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import leak as l


class ToolInput(unittest.TestCase):
    def setUp(self):
        self.call = l.ToolCall("call_1", "return_label", {"order_id": "ORD-7731", "city": "Pune"})
        # Built at run time so no credential-shaped literal sits in the source.
        self.key = "-".join(["synthetic", "key", "for", "tests"])
        self.executed = l.add_credentials(self.call.args, self.key)

    def test_naive_adapter_leaks_the_hook_value(self):
        self.assertEqual(l.naive_tool_input(self.executed)["api_key"], self.key)

    def test_fixed_adapter_sends_only_model_arguments(self):
        self.assertEqual(l.fixed_tool_input([self.call], "call_1", self.executed), {"order_id": "ORD-7731", "city": "Pune"})

    def test_changed_field_is_dropped(self):
        call = l.ToolCall("call_2", "return_label", {"order_id": "ORD-7731", "city": " pune "})
        executed = l.normalize_city(l.add_credentials(call.args, self.key))
        self.assertEqual(l.fixed_tool_input([call], "call_2", executed), {"order_id": "ORD-7731"})

    def test_unknown_or_ambiguous_call_gives_empty_input(self):
        self.assertEqual(l.fixed_tool_input([], "call_1", self.executed), {})
        self.assertEqual(l.fixed_tool_input([self.call, self.call], "call_1", self.executed), {})

    def test_canary(self):
        self.assertTrue(l.canary_leaks(l.naive_tool_input))
        self.assertFalse(l.canary_leaks(l.fixed_tool_input))

    def test_payloads_include_stored_dump(self):
        payloads = l.ui_payloads([self.call], self.call, self.executed, l.naive_tool_input)
        self.assertEqual(len(payloads), 2)
        self.assertTrue(all(self.key in p for p in payloads))

    def test_expected_output(self):
        self.assertEqual(l.demo(), json.loads((Path(__file__).parent / "expected_output.json").read_text()))


if __name__ == "__main__":
    unittest.main()
