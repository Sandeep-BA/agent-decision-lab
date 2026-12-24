"""Write tools_list.json: a synthetic MCP tools/list result for Belgavi's Book Store. Author: Sandeep Belgavi."""
import json
from pathlib import Path


def order_schema(lines):
    defs = {f'Line{i}': {'type': 'object', 'description': f'Order line {i} of a Belgavi Book Store order', 'properties': {
        'isbn': {'type': 'string', 'pattern': '^97[89][0-9]{10}$'}, 'title': {'type': 'string', 'maxLength': 200},
        'quantity': {'type': 'integer', 'minimum': 1}, 'pagesTotal': {'type': 'integer', 'minimum': 0},
        'status': {'type': 'string', 'enum': ['ordered', 'packed', 'shipped', 'returned', 'refunded']}},
        'required': ['isbn', 'quantity']} for i in range(lines)}
    return {'type': 'object', '$defs': defs, 'properties': {f'line{i}': {'$ref': f'#/$defs/Line{i}'} for i in range(lines)}}


case = {'type': 'object', 'properties': {'caseId': {'type': 'string'}, 'status': {'type': 'string'}, 'customer': {'type': 'string'}}}
localized = {'type': 'object', 'description': '\u0caa\u0cc1\u0cb8\u0ccd\u0ca4\u0c95' * 2000, 'properties': {'isbn': {'type': 'string'}}}
tools = [
    {'name': 'get_case', 'inputSchema': {'type': 'object'}, 'outputSchema': case},
    {'name': 'add_note', 'inputSchema': {'type': 'object'}},
    {'name': 'list_order_lines', 'inputSchema': {'type': 'object'}, 'outputSchema': order_schema(40)},
    {'name': 'export_catalog', 'inputSchema': {'type': 'object'}, 'outputSchema': order_schema(60)},
    {'name': 'localized_blurb', 'inputSchema': {'type': 'object'}, 'outputSchema': localized},
]
Path(__file__).with_name('tools_list.json').write_text(json.dumps({'tools': tools}, ensure_ascii=False), encoding='utf-8')
