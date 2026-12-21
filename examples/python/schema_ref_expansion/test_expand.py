"""Expected outcomes for the $ref expansion example. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import unittest

from expand import BudgetExceeded, count, doubling_schema, inline, nodes

try:
    from importlib.metadata import version
    from google.adk.tools._gemini_schema_util import _dereference_schema
    ADK = version("google-adk")
except Exception:  # google-adk is optional for these tests
    ADK = None


class Expansion(unittest.TestCase):
    def test_closed_form(self):
        for levels in range(0, 25):
            c = count(doubling_schema(levels))
            self.assertEqual(c["expansions"], 2 ** (levels + 1) - 1)
            self.assertEqual(c["max_depth"], levels + 1)

    def test_count_equals_the_built_result(self):
        for fan in (1, 2, 3):
            for levels in range(0, 8):
                s = doubling_schema(levels, fan)
                self.assertEqual(count(s)["nodes"], nodes(inline(s, 64, 10**6)), (fan, levels))

    def test_budget_fails_closed(self):
        self.assertEqual(nodes(inline(doubling_schema(10))), 6144)
        with self.assertRaisesRegex(BudgetExceeded, "2048"):
            inline(doubling_schema(11))
        with self.assertRaisesRegex(BudgetExceeded, "depth 33"):
            inline(doubling_schema(40, fan_out=1))

    def test_cycle_becomes_a_placeholder(self):
        s = {"type": "object", "properties": {"next": {"$ref": "#/$defs/Node"}},
             "$defs": {"Node": {"type": "object", "properties": {"next": {"$ref": "#/$defs/Node"}}}}}
        out = inline(s)
        self.assertIn("circular", out["properties"]["next"]["properties"]["next"]["description"])
        self.assertEqual(count(s)["expansions"], 2)

    def test_sibling_keywords_survive(self):
        s = {"type": "object", "properties": {"a": {"$ref": "#/$defs/T", "description": "kept"}},
             "$defs": {"T": {"type": "string"}}}
        self.assertEqual(inline(s)["properties"]["a"], {"type": "string", "description": "kept"})

    @unittest.skipIf(ADK is None, "google-adk not installed")
    def test_adk_agrees_on_nodes_below_the_limit(self):
        for levels in (6, 8, 10):
            s = doubling_schema(levels)
            self.assertEqual(nodes(_dereference_schema(s)), count(s)["nodes"])

    @unittest.skipIf(ADK is None or ADK < "2.17", "bounds exist from google-adk 2.17.0")
    def test_adk_2_17_bounds(self):
        with self.assertRaisesRegex(ValueError, "2048"):
            _dereference_schema(doubling_schema(11))
        with self.assertRaises(ValueError):
            _dereference_schema(doubling_schema(40, fan_out=1))


if __name__ == "__main__":
    unittest.main()
