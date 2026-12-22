"""How three Python spellings of an optional choice survive strict conversion. Author: Sandeep Belgavi.

The schemas come from the MCP Python SDK, so this is what a typical Python server publishes.
"""
from __future__ import annotations

import asyncio
import enum
import importlib.metadata
import json
from typing import Literal, Optional

from agents.mcp import MCPUtil
from mcp.server.mcpserver import MCPServer

from strict_args import Recorder


class Sort(str, enum.Enum):
    oldest = "oldest"
    newest = "newest"


def literal(case_id: str, sort: Literal["oldest", "newest"] = "oldest"): ...
def enum_class(case_id: str, sort: Sort = Sort.oldest): ...
def optional_enum(case_id: str, sort: Optional[Sort] = None): ...


def still_mandatory(schema: dict) -> list[str]:
    """Optional properties that 0.29.0 cannot widen: no type of their own, and null not allowed already."""
    required = set(schema.get("required", []))
    return [name for name, prop in schema.get("properties", {}).items()
            if name not in required and "type" not in prop
            and not any(s.get("type") == "null" for s in prop.get("anyOf", []))]


def styles() -> dict:
    out = {}
    for fn in (literal, enum_class, optional_enum):
        app = MCPServer("notes")
        app.tool()(fn)
        tool = asyncio.run(app.list_tools())[0]
        schema = tool.input_schema
        found = still_mandatory(schema)
        # If the conversion raises, the SDK logs it at info level and publishes the original, non-strict schema.
        converted = MCPUtil.to_function_tool(tool, server=Recorder(), convert_schemas_to_strict=True)
        shown = converted.params_json_schema
        nullable = any(s.get("type") == "null" for s in shown["properties"]["sort"].get("anyOf", []))
        out[fn.__name__] = {"published": schema["properties"]["sort"], "strict": converted.strict_json_schema,
                            "can_be_left_out": nullable or "sort" not in shown["required"],
                            "still_mandatory": found}
    return out


if __name__ == "__main__":
    print("openai-agents", importlib.metadata.version("openai-agents"), "mcp", importlib.metadata.version("mcp"))
    for name, r in styles().items():
        print(name)
        for k, v in r.items():
            print(f"  {k:16}", json.dumps(v))
