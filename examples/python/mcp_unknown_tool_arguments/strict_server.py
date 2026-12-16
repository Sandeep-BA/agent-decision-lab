"""An MCPServer that rejects unknown tool arguments with a hint, and advertises closed input schemas.

Author: Sandeep Belgavi. Written against the MCP Python SDK 2.3.0 (mcp.server.mcpserver.MCPServer).
Usage: python strict_server.py   (calls a tool in process with a misspelled argument and prints the result)
"""
import asyncio
import copy
import difflib
import json

from mcp import Client
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError


def reject_unknown(schema: dict, arguments: dict) -> None:
    allowed = set(schema.get('properties', {}))
    unknown = sorted(set(arguments) - allowed)
    if unknown:
        hint = {u: difflib.get_close_matches(u, allowed, n=1) for u in unknown}
        raise ToolError(f'unknown arguments {unknown}; did you mean {hint}?')


class StrictMCPServer(MCPServer):
    """Checks raw argument keys against the tool's advertised schema before the SDK binds them."""

    async def call_tool(self, name, arguments, context=None):
        schema = self._tool_input_schema(name)
        if schema is not None:
            reject_unknown(schema, arguments)
        return await super().call_tool(name, arguments, context)

    async def list_tools(self):
        tools = await super().list_tools()
        for t in tools:
            s = copy.deepcopy(t.input_schema)
            s.setdefault('additionalProperties', False)
            t.input_schema = s
        return tools


server = StrictMCPServer('belgavi-book-store-helpdesk-strict')
calls = []


@server.tool()
def close_case(case_id: str, notify_customer: bool = False) -> str:
    """Close a help-desk case. notify_customer defaults to the safe value, False."""
    calls.append({'case_id': case_id, 'notify_customer': notify_customer})
    return f'closed {case_id}, notify_customer={notify_customer}'


async def main():
    async with Client(server) as c:
        schema = (await c.list_tools()).tools[0].input_schema
        r = await c.call_tool('close_case', {'case_id': 'CASE-1042', 'notify_custmer': False})
        print(json.dumps({'advertised_additionalProperties': schema.get('additionalProperties'), 'is_error': r.is_error,
                          'text': ' '.join(getattr(b, 'text', '') for b in r.content), 'tool_calls': calls}, indent=1))


if __name__ == '__main__':
    asyncio.run(main())
