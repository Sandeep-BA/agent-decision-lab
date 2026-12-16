"""What an MCP Python SDK 2.3.0 server does with a misspelled tool argument. Author: Sandeep Belgavi.
In-process client and server; no model, no network."""
import asyncio, json
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field
from mcp import Client
from mcp.server.mcpserver import MCPServer

server = MCPServer('belgavi-book-store-helpdesk')
calls = []


@server.tool()
def close_case(case_id: str, notify_customer: bool = True) -> str:
    """Close a help-desk case for Belgavi's Book Store."""
    calls.append({'tool': 'close_case', 'case_id': case_id, 'notify_customer': notify_customer})
    return f'closed {case_id}, notify_customer={notify_customer}'


class RefundArgs(BaseModel):
    model_config = ConfigDict(extra='forbid')
    case_id: str
    amount: Annotated[float, Field(gt=0)]
    notify_customer: bool = True


@server.tool()
def issue_refund(args: RefundArgs) -> str:
    """Refund a book order on a help-desk case (strict nested model)."""
    calls.append({'tool': 'issue_refund', **args.model_dump()})
    return f'refunded {args.amount} on {args.case_id}'


async def main():
    out = {}
    async with Client(server) as c:
        tools = {t.name: t.input_schema for t in (await c.list_tools()).tools}
        out['close_case_input_schema'] = tools['close_case']
        out['issue_refund_input_schema'] = tools['issue_refund']
        for label, name, args in [
            ('correct', 'close_case', {'case_id': 'CASE-1042', 'notify_customer': False}),
            ('misspelled notify_custmer', 'close_case', {'case_id': 'CASE-1042', 'notify_custmer': False}),
            ('camelCase notifyCustomer', 'close_case', {'case_id': 'CASE-1042', 'notifyCustomer': False}),
            ('string "false"', 'close_case', {'case_id': 'CASE-1042', 'notify_customer': 'false'}),
            ('nested strict, misspelled', 'issue_refund', {'args': {'case_id': 'CASE-1043', 'amount': 12.5, 'notify_custmer': False}}),
            ('nested strict, top-level extra', 'issue_refund', {'args': {'case_id': 'CASE-1043', 'amount': 12.5}, 'dry_run': True}),
        ]:
            r = await c.call_tool(name, args)
            text = ' '.join(getattr(b, 'text', '') for b in r.content)
            out[label] = {'is_error': r.is_error, 'text': text[:200]}
    out['calls_seen_by_tool_code'] = calls
    print(json.dumps(out, indent=1, default=str))

if __name__ == "__main__":
    asyncio.run(main())
