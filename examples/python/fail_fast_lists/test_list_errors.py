"""Tests for the size of validation errors. Author: Sandeep Belgavi."""
import asyncio
import importlib.metadata
import unittest

from list_errors import AllErrors, Bounded, FirstError, LengthOnly, body, measure, tool_call

try:
    MCP = tuple(int(x) for x in importlib.metadata.version("mcp").split(".")[:3])
except importlib.metadata.PackageNotFoundError:
    MCP = None


class ErrorTests(unittest.TestCase):
    def test_plain_list_reports_every_item(self):
        r = measure(AllErrors, body(2000))
        self.assertEqual(r["errors"], 2000)
        self.assertGreater(r["message_bytes"], 30 * len(body(2000)))

    def test_fail_fast_reports_one(self):
        self.assertEqual(measure(FirstError, body(2000))["errors"], 1)
        self.assertEqual(measure(FirstError, body(2000, "last"))["errors"], 1)

    def test_a_length_limit_alone_still_multiplies_below_the_limit(self):
        self.assertEqual(measure(LengthOnly, body(1000))["errors"], 1000)
        self.assertEqual(measure(LengthOnly, body(2000))["errors"], 1)
        self.assertEqual(measure(Bounded, body(1000))["errors"], 1)

    def test_good_input_passes_everywhere(self):
        for model in (AllErrors, FirstError, Bounded):
            self.assertEqual(measure(model, body(1000, "none"))["errors"], 0)

    @unittest.skipUnless(MCP, "mcp is not installed")
    def test_tool_error_growth(self):
        small, large = asyncio.run(tool_call(10)), asyncio.run(tool_call(1000))
        if MCP >= (1, 30, 1):
            self.assertEqual(small["chars"], large["chars"])
        else:
            self.assertGreater(large["chars"], 50 * small["chars"])


if __name__ == "__main__":
    unittest.main()
