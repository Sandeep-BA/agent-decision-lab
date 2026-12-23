"""Which MCP tool result blocks reach the model in Pydantic AI. Author: Sandeep Belgavi.

An in-process MCP server (MCP Python SDK 2.x MCPServer) returns one tool result with
five text blocks that differ only in annotations.audience. A FunctionModel stands in for
the model: it calls the tool once and records the tool return it is shown. No model
provider is contacted.
"""
import asyncio
import json
import os

os.environ.setdefault('PYDANTIC_AI_NO_BANNER', '1')

import pydantic_ai
from mcp.server.mcpserver import MCPServer
from mcp.types import Annotations, TextContent
from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.mcp import MCPToolset
from pydantic_ai.models.function import FunctionModel

BLOCKS = [
    ('none', None, 'CASE-9540: order of 3 books, 1 damaged in transit.'),
    ('assistant', ['assistant'], 'Refund limit for this case: 1 book.'),
    ('both', ['user', 'assistant'], 'Replacement ships tomorrow.'),
    ('user', ['user'], 'For Geetha in the help-desk app: customer phone 555-0142.'),
    ('empty', [], 'Debug: shard 7, request 4411.'),
]


def build_server():
    server = MCPServer('belgavi-store')

    @server.tool()
    def case_summary(case_id: str) -> list[TextContent]:
        """Summary of a help-desk case."""
        return [TextContent(type='text', text=text, annotations=None if aud is None else Annotations(audience=aud))
                for _, aud, text in BLOCKS]

    return server


def run():
    seen = []

    def model(messages, info):
        returns = [p for m in messages for p in getattr(m, 'parts', []) if isinstance(p, ToolReturnPart)]
        if not returns:
            return ModelResponse(parts=[ToolCallPart('case_summary', {'case_id': 'CASE-9540'})])
        seen.append(returns[-1])
        return ModelResponse(parts=[TextPart('done')])

    agent = Agent(FunctionModel(model), toolsets=[MCPToolset(build_server())])
    asyncio.run(agent.run('Summarize CASE-9540'))
    part = seen[0]
    shown = json.dumps(part.content, default=str) + ' ' + str(part.model_response_str() if hasattr(part, 'model_response_str') else '')
    reached = {label: text in shown for label, _, text in BLOCKS}
    meta = None
    try:
        from pydantic_ai.mcp import get_mcp_tool_result_metadata
        md = get_mcp_tool_result_metadata(part)
        meta = None if md is None else [str(u.content) for u in md.user_content]
    except ImportError:
        pass
    return {'pydantic_ai': pydantic_ai.__version__, 'reached_model': reached, 'user_content_in_metadata': meta}


if __name__ == '__main__':
    print(json.dumps(run(), indent=1))
