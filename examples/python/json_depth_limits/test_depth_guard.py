"""Tests for the depth guard. Author: Sandeep Belgavi."""
import json, sys, unittest
from depth_guard import TooDeep, jsonrpc_error_for, loads_bounded, max_depth

class Tests(unittest.TestCase):
    def test_counts_depth(self):
        self.assertEqual(max_depth('{"a": [1, {"b": []}]}'), 4)
    def test_ignores_brackets_in_strings(self):
        self.assertEqual(max_depth('{"note": "[[[ \\" ]]]"}'), 1)
    def test_rejects_before_parsing(self):
        with self.assertRaises(TooDeep):
            loads_bounded("[" * 65 + "]" * 65, 64)
        self.assertEqual(loads_bounded("[" * 64 + "]" * 64, 64), json.loads("[" * 64 + "]" * 64))
    def test_guard_handles_depth_the_parser_cannot(self):
        deep = "[" * 100000 + "]" * 100000
        with self.assertRaises(RecursionError):
            json.loads(deep)
        self.assertEqual(max_depth(deep), 100000)
    def test_jsonrpc_parse_error(self):
        err = jsonrpc_error_for("[" * 100 + "]" * 100)
        self.assertEqual(err["error"]["code"], -32700)
        self.assertIsNone(jsonrpc_error_for('{"jsonrpc":"2.0","method":"m","id":1}'))

if __name__ == "__main__":
    unittest.main()
