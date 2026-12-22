"""What strict schema conversion does to optional MCP arguments in openai-agents. Author: Sandeep Belgavi.

A stand-in MCP server records the arguments that reach it. No model is called: the script plays the model
and sends the smallest argument object that the converted schema accepts.
"""
from __future__ import annotations

import asyncio
import importlib.metadata
import json
import warnings

from agents import Agent, RunContextWrapper
from agents.mcp import MCPServer, MCPUtil
from agents.tool_context import ToolContext
from mcp.types import CallToolResult, TextContent, Tool

warnings.filterwarnings("ignore")

NOTES = {
    "type": "object",
    "properties": {
        "case_id": {"type": "string"},
        "first": {"type": "integer", "minimum": 1},
        "last": {"type": "integer", "minimum": 1},
        "assignee": {"type": ["string", "null"], "description": "null means unassigned"},
        "sort": {"enum": ["oldest", "newest"]},
        "filter": {"type": "object", "properties": {"author": {"type": "string"}}},
    },
    "required": ["case_id"],
}


class Recorder(MCPServer):
    """In-process server for one tool that refuses `first` together with `last`."""

    def __init__(self):
        super().__init__()
        self.received = []

    @property
    def name(self):
        return "notes"

    async def connect(self):
        pass

    async def cleanup(self):
        pass

    async def list_tools(self, run_context=None, agent=None):
        return [Tool(name="read_notes", inputSchema=NOTES)]

    async def call_tool(self, tool_name, arguments, meta=None):
        self.received.append(arguments)
        a = arguments or {}
        text = "error: first and last cannot be used together" if "first" in a and "last" in a else "ok"
        return CallToolResult(content=[TextContent(type="text", text=text)])

    async def list_prompts(self):
        raise NotImplementedError

    async def get_prompt(self, name, arguments=None):
        raise NotImplementedError


def smallest(schema: dict):
    """The argument a model would send if it wants to leave everything optional out."""
    if "anyOf" in schema:
        kinds = [s.get("type") for s in schema["anyOf"]]
        return None if "null" in kinds else smallest(schema["anyOf"][0])
    kind = schema.get("type")
    if isinstance(kind, list):
        return None if "null" in kind else smallest({**schema, "type": kind[0]})
    if "enum" in schema:
        return schema["enum"][0]
    if kind == "object":
        return {k: smallest(schema["properties"][k]) for k in schema.get("required", [])}
    return {"string": "CASE-9402", "integer": 1}.get(kind)


async def probe(strict: bool) -> dict:
    server = Recorder()
    tool = (await server.list_tools())[0]
    fn = MCPUtil.to_function_tool(tool, server=server, convert_schemas_to_strict=strict)
    sent = smallest(fn.params_json_schema)
    raw = json.dumps(sent)
    ctx = ToolContext(context=None, tool_name=fn.name, tool_call_id="call_1", tool_arguments=raw)
    answer = await fn.on_invoke_tool(ctx, raw)
    text = answer.get("text") if isinstance(answer, dict) else getattr(answer, "text", str(answer))
    return {"strict": fn.strict_json_schema, "required": fn.params_json_schema["required"],
            "first": fn.params_json_schema["properties"]["first"], "sort": fn.params_json_schema["properties"]["sort"],
            "sent": sent, "received": server.received[0], "answer": text}


if __name__ == "__main__":
    print("openai-agents", importlib.metadata.version("openai-agents"))
    for strict in (False, True):
        r = asyncio.run(probe(strict))
        print("convert_schemas_to_strict =", strict)
        for k, v in r.items():
            print(f"  {k:9}", json.dumps(v))
