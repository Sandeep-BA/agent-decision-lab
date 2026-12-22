"""How many errors does one bad list produce? Author: Sandeep Belgavi.

Measures plain Pydantic lists with and without fail_fast, and a FastMCP tool in the installed mcp version.
"""
from __future__ import annotations

import asyncio
import importlib.metadata
import json
import statistics
import time
from typing import Annotated

from pydantic import BaseModel, Field, ValidationError


class AllErrors(BaseModel):
    order_ids: list[int]


class FirstError(BaseModel):
    order_ids: Annotated[list[int], Field(fail_fast=True)]


class LengthOnly(BaseModel):
    order_ids: Annotated[list[int], Field(max_length=1000)]


class Bounded(BaseModel):
    order_ids: Annotated[list[int], Field(max_length=1000, fail_fast=True)]


def body(n: int, bad: str = "all") -> str:
    """JSON with n order ids; `bad` says which are not integers: all, last or none."""
    ids = ["x"] * n if bad == "all" else list(range(n - 1)) + ["x"] if bad == "last" else list(range(n))
    return json.dumps({"order_ids": ids})


def measure(model, raw: str) -> dict:
    times = []
    for _ in range(3):
        start = time.perf_counter()
        errors, text = 0, ""
        try:
            model.model_validate_json(raw)
        except ValidationError as e:
            errors, text = e.error_count(), str(e)
        times.append((time.perf_counter() - start) * 1000)
    return {"errors": errors, "message_bytes": len(text.encode()), "ms": round(statistics.median(times), 1)}


async def tool_call(n: int) -> dict:
    """Call a FastMCP tool in process; return the size of the error text that a client would receive."""
    from mcp.server.fastmcp import FastMCP

    app = FastMCP("orders")

    @app.tool()
    def label_orders(order_ids: list[int]) -> str:
        return f"{len(order_ids)} labelled"

    start = time.perf_counter()
    try:
        await app.call_tool("label_orders", {"order_ids": ["x"] * n})
        text = "accepted"
    except Exception as e:
        text = str(e)
    return {"chars": len(text), "ms": round((time.perf_counter() - start) * 1000, 1), "start": text[:160].replace("\n", " / ")}


if __name__ == "__main__":
    print("pydantic", importlib.metadata.version("pydantic"), "mcp", importlib.metadata.version("mcp"))
    for n in (10, 1000, 100_000):
        raw = body(n)
        print(f"{n} bad items, request {len(raw)} bytes")
        for model in (AllErrors, FirstError, LengthOnly, Bounded):
            print(f"  {model.__name__:10}", measure(model, raw))
    raw = body(100_000, "last")
    print("100000 items, only the last is bad:", {m.__name__: measure(m, raw) for m in (AllErrors, FirstError, Bounded)})
    raw = body(100_000, "none")
    print("100000 good items:", {m.__name__: measure(m, raw) for m in (AllErrors, FirstError, Bounded)})
    for n in (10, 1000, 100_000):
        print("FastMCP tool", n, asyncio.run(tool_call(n)))
