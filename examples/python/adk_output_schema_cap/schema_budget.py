"""Pre-flight for google-adk 2.17: which MCP output schemas will be dropped from the declaration.

Author: Sandeep Belgavi. Standard library only. Reads a tools/list result (JSON) and applies the rule
that google-adk 2.17.0 applies in McpTool._build_declaration: the output schema is serialized with
separators (',', ':') and ensure_ascii=False, and dropped when longer than 16,384 characters unless
include_output_schema is set. probe_adk.py checks this against the real package.
"""
import json
import sys
from pathlib import Path

CAP = 16 * 1024


def serialized_length(schema):
    return len(json.dumps(schema, separators=(',', ':'), ensure_ascii=False))


def adk_decision(schema, include=None, version='2.17.0'):
    """Return 'sent', 'dropped' or 'no schema' for one tool, as google-adk does by default."""
    if not schema:
        return 'no schema'
    if version.startswith('2.16'):
        if include is not None:
            raise TypeError('include_output_schema is not a parameter before google-adk 2.17.0')
        return 'sent'
    if include is True:
        return 'sent'
    if include is False:
        return 'dropped'
    return 'dropped' if serialized_length(schema) > CAP else 'sent'


def strip_descriptions(schema):
    """A smaller schema with the same structure: drop description, title and examples keywords."""
    if isinstance(schema, dict):
        return {k: strip_descriptions(v) for k, v in schema.items() if k not in ('description', 'title', 'examples')}
    if isinstance(schema, list):
        return [strip_descriptions(v) for v in schema]
    return schema


def report(tools):
    rows = []
    for t in tools:
        schema = t.get('outputSchema')
        n = serialized_length(schema) if schema else 0
        slim = serialized_length(strip_descriptions(schema)) if schema else 0
        rows.append({'tool': t['name'], 'chars': n, 'adk_2_16': adk_decision(schema, version='2.16.1'),
                     'adk_2_17': adk_decision(schema), 'chars_without_descriptions': slim,
                     'fits_after_strip': bool(schema) and slim <= CAP})
    return rows


def main(argv):
    path = Path(argv[0]) if argv else Path(__file__).with_name('tools_list.json')
    tools = json.loads(path.read_text(encoding='utf-8'))['tools']
    for r in report(tools):
        print(f"{r['tool']:<22} {r['chars']:>6} chars  2.16.1: {r['adk_2_16']:<9} 2.17.0: {r['adk_2_17']:<9} "
              f"without descriptions: {r['chars_without_descriptions']:>6} ({'fits' if r['fits_after_strip'] else 'still over' if r['chars'] else '-'})")


if __name__ == '__main__':
    main(sys.argv[1:])
