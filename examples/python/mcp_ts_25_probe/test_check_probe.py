"""Tests for check_probe.py against recorded and altered probe results. Author: Sandeep Belgavi."""
import copy
import json
import unittest
from pathlib import Path

import check_probe as c

HERE = Path(__file__).parent


def load(name):
    return json.loads((HERE / "recorded" / name).read_text(encoding="utf-8"))


class Recorded(unittest.TestCase):
    def test_2_4_0_leaves_content_empty(self):
        r = c.check(load("result-2.4.0.json"))
        self.assertFalse(r["structured_only_gets_text_block"])
        self.assertTrue(r["explicit_empty_content_kept"])

    def test_2_5_0_adds_text_block_equal_to_json(self):
        r = c.check(load("result-2.5.0.json"))
        self.assertTrue(r["structured_only_gets_text_block"])
        self.assertTrue(r["text_block_equals_structured_content"])
        self.assertTrue(r["explicit_empty_content_kept"])
        self.assertFalse(r["server_saw_traceparent"], "telemetry is off unless enabled")

    def test_2_5_0_otel_propagates_trace(self):
        r = c.check(load("result-2.5.0-otel.json"))
        self.assertTrue(r["server_saw_traceparent"])
        self.assertTrue(r["traceparent_trace_matches_call_span"])
        self.assertEqual(r["tool_calls_with_one_trace"],
                         ["tools/call return_status", "tools/call return_status_empty_content"])
        self.assertEqual(r["tool_calls_with_split_trace"], [])

    def test_malformed_traceparent_is_rejected(self):
        bad = load("result-2.5.0-otel.json")
        bad["serverSawMeta"]["traceparent"] = "00-xyz-1-01"
        self.assertFalse(c.check(bad)["server_saw_traceparent"])

    def test_split_trace_is_reported(self):
        bad = copy.deepcopy(load("result-2.5.0-otel.json"))
        for s in bad["spans"]:
            if s["name"] == "tools/call return_status" and s["kind"] == c.SERVER:
                s["traceId"] = "00000000"
        self.assertEqual(c.check(bad)["tool_calls_with_split_trace"], ["tools/call return_status"])

    def test_expected_output(self):
        expected = json.loads((HERE / "expected_output.json").read_text())
        files = [str(HERE / "recorded" / n) for n in ("result-2.4.0.json", "result-2.5.0.json", "result-2.5.0-otel.json")]
        self.assertEqual(c.main(files), expected)


if __name__ == "__main__":
    unittest.main()
