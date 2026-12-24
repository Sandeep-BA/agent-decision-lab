"""Tests for schema_budget.py. Author: Sandeep Belgavi. Run: python -m unittest -v

The last test class runs only when google-adk 2.17.0 is installed (pip install -r requirements.txt)
and compares the pre-flight with the real McpTool declaration.
"""
import json
import unittest
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from schema_budget import CAP, adk_decision, report, serialized_length, strip_descriptions

HERE = Path(__file__).resolve().parent
TOOLS = json.loads((HERE / 'tools_list.json').read_text(encoding='utf-8'))['tools']


def adk_version():
    try:
        return version('google-adk')
    except PackageNotFoundError:
        return None


class Rule(unittest.TestCase):
    def test_boundary(self):
        base = {'type': 'object', 'description': ''}
        base['description'] = 'x' * (CAP - serialized_length(base))
        self.assertEqual(serialized_length(base), 16384)
        self.assertEqual(adk_decision(base), 'sent')
        base['description'] += 'x'
        self.assertEqual(adk_decision(base), 'dropped')
        self.assertEqual(adk_decision(base, include=True), 'sent')
        self.assertEqual(adk_decision({'type': 'object'}, include=False), 'dropped')

    def test_2_16_sends_everything_and_has_no_parameter(self):
        self.assertEqual(adk_decision(TOOLS[3]['outputSchema'], version='2.16.1'), 'sent')
        with self.assertRaises(TypeError):
            adk_decision(TOOLS[3]['outputSchema'], include=True, version='2.16.1')

    def test_length_counts_characters_not_bytes(self):
        s = TOOLS[4]['outputSchema']
        self.assertEqual(serialized_length(s), 12074)
        self.assertEqual(len(json.dumps(s, separators=(',', ':'), ensure_ascii=False).encode('utf-8')), 36074)
        self.assertEqual(adk_decision(s), 'sent')

    def test_fixture_report(self):
        rows = {r['tool']: r for r in report(TOOLS)}
        self.assertEqual([rows[t]['adk_2_17'] for t in ('get_case', 'add_note', 'list_order_lines', 'export_catalog')],
                         ['sent', 'no schema', 'dropped', 'dropped'])
        self.assertEqual((rows['list_order_lines']['chars'], rows['export_catalog']['chars']), (17522, 26282))
        self.assertTrue(rows['list_order_lines']['fits_after_strip'])
        self.assertFalse(rows['export_catalog']['fits_after_strip'])

    def test_strip_keeps_structure(self):
        s = strip_descriptions(TOOLS[2]['outputSchema'])
        self.assertEqual(s['properties']['line0'], {'$ref': '#/$defs/Line0'})
        self.assertNotIn('description', json.dumps(s))


@unittest.skipUnless((adk_version() or '').startswith('2.17'), 'google-adk 2.17 not installed')
class AgainstGoogleAdk(unittest.TestCase):
    def test_preflight_matches_mcp_tool(self):
        from google.adk.tools.mcp_tool.mcp_tool import McpTool
        from mcp.types import Tool
        for t in TOOLS:
            for include in (None, True, False):
                kw = {} if include is None else {'include_output_schema': include}
                tool = McpTool(mcp_tool=Tool(name=t['name'], inputSchema=t['inputSchema'], outputSchema=t.get('outputSchema')),
                               mcp_session_manager=None, **kw)
                got = tool._get_declaration().response_json_schema is not None
                want = adk_decision(t.get('outputSchema'), include)
                self.assertEqual(got, want == 'sent', (t['name'], include))


if __name__ == '__main__':
    unittest.main()
