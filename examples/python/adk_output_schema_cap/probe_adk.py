"""Probe: does ADK send an MCP tool's outputSchema as response_json_schema? Author: Sandeep Belgavi.
Runs offline: it builds declarations only; no MCP server or model is contacted."""
import json, logging
from importlib.metadata import version
from mcp.types import Tool
from google.adk.tools.mcp_tool.mcp_tool import McpTool

logging.basicConfig(level=logging.WARNING, format='%(levelname)s %(message)s')

def schema_of_length(n):
    base = {'type': 'object', 'properties': {'caseId': {'type': 'string'}, 'note': {'type': 'string', 'description': ''}}}
    empty = len(json.dumps(base, separators=(',', ':'), ensure_ascii=False))
    base['properties']['note']['description'] = 'x' * (n - empty)
    assert len(json.dumps(base, separators=(',', ':'), ensure_ascii=False)) == n
    return base

def order_schema(lines):
    # A realistic generated schema: one $defs entry per field of a book order line, repeated.
    defs = {f'Line{i}': {'type': 'object', 'description': f'Order line {i} of a Belgavi Book Store order', 'properties': {
        'isbn': {'type': 'string', 'pattern': '^97[89][0-9]{10}$'}, 'title': {'type': 'string', 'maxLength': 200},
        'quantity': {'type': 'integer', 'minimum': 1}, 'pagesTotal': {'type': 'integer', 'minimum': 0},
        'status': {'type': 'string', 'enum': ['ordered', 'packed', 'shipped', 'returned', 'refunded']}},
        'required': ['isbn', 'quantity']} for i in range(lines)}
    return {'type': 'object', '$defs': defs, 'properties': {f'line{i}': {'$ref': f'#/$defs/Line{i}'} for i in range(lines)}}

def decl(out_schema, include=None):
    tool = Tool(name='get_case', description='Read one help-desk case', inputSchema={'type': 'object', 'properties': {'caseId': {'type': 'string'}}}, outputSchema=out_schema)
    kw = {} if include is None else {'include_output_schema': include}
    try:
        t = McpTool(mcp_tool=tool, mcp_session_manager=None, **kw)
    except TypeError as e:
        return 'TypeError: ' + str(e)[:80]
    d = t._get_declaration()
    return 'sent' if d.response_json_schema is not None else 'dropped'

rows = []
for label, s in [('1,000 chars', schema_of_length(1000)), ('16,384 chars', schema_of_length(16384)), ('16,385 chars', schema_of_length(16385)),
                 ('order schema, 40 lines', order_schema(40)), ('order schema, 60 lines', order_schema(60))]:
    n = len(json.dumps(s, separators=(',', ':'), ensure_ascii=False))
    rows.append({'schema': label, 'serialized_chars': n, 'default': decl(s), 'include=True': decl(s, True), 'include=False': decl(s, False)})
print(json.dumps({'google-adk': version('google-adk'), 'mcp': version('mcp'), 'google-genai': version('google-genai'), 'rows': rows}, indent=1))
