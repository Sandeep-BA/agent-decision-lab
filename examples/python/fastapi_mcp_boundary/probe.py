"""What app.mcp() in FastAPI 0.169 exposes, and what it does not protect. Author: Sandeep Belgavi."""
import asyncio
import json
import secrets
import sys
from typing import Annotated

import fastapi
import fastmcp
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.testclient import TestClient
from fastmcp.dependencies import Depends as MCPDepends
from fastmcp.server.auth import StaticTokenVerifier
from fastmcp.utilities.asgi_transport import run_asgi_lifespan
from fastmcp.utilities.tests import ASGIServer

KEY = secrets.token_hex(8)  # synthetic, new for every run
TOKEN = secrets.token_hex(8)
STOCK = {"BOOK-1": 5}
LOG = []


def require_key(x_api_key: Annotated[str | None, Header()] = None):
    if x_api_key != KEY:
        raise HTTPException(401, "key required")
    return "Geetha"


def current_user():
    return "Geetha"


def build(auth=None):
    app = FastAPI(title="Belgavi's Book Store", dependencies=[Depends(require_key)])

    @app.middleware("http")
    async def record(request: Request, call_next):
        response = await call_next(request)
        LOG.append((request.method, request.url.path, response.status_code))
        return response

    @app.get("/stock/{book}")
    def read_stock(book: str) -> int:
        return STOCK[book]

    mcp = app.mcp(**({"auth": auth} if auth else {}))

    @mcp.tool
    def get_stock(book: str) -> int:
        """Units of one book in stock."""
        return STOCK[book]

    @mcp.tool
    def close_case_fastapi_depends(case: str, user: Annotated[str, Depends(current_user)] = "nobody") -> str:
        """Close a case. The user is declared with FastAPI's Depends only."""
        return f"{case} closed by {user}"

    @mcp.tool
    def close_case_mcp_depends(case: str, user: Annotated[str, Depends(current_user), MCPDepends(current_user)]) -> str:
        """Close a case. The user is declared for both frameworks."""
        return f"{case} closed by {user}"

    @mcp.tool
    def broken(book: str) -> int:
        """Raise an error with an internal detail."""
        raise ValueError("internal path /srv/stock.db")

    return app


async def as_client(app, token=None):
    out = {}
    server = ASGIServer(url="http://localhost/mcp", app=app, transport_type="http")
    async with run_asgi_lifespan(app), server.client(**({"auth": token} if token else {})) as c:
        tools = await c.list_tools()
        out["tools"] = {t.name: sorted(t.inputSchema["properties"]) if hasattr(t, "inputSchema") else sorted(t.input_schema["properties"]) for t in tools}
        out["get_stock without a key"] = (await c.call_tool("get_stock", {"book": "BOOK-1"})).data
        async def call(name, args):
            r = await c.call_tool(name, args, raise_on_error=False)
            return {"error": r.is_error, "text": r.content[0].text if r.content else ""}
        out["fastapi depends, user omitted"] = await call("close_case_fastapi_depends", {"case": "CASE-7"})
        out["fastapi depends, user sent"] = await call("close_case_fastapi_depends", {"case": "CASE-7", "user": "Hansini"})
        out["both depends, user omitted"] = await call("close_case_mcp_depends", {"case": "CASE-7"})
        out["both depends, user sent"] = await call("close_case_mcp_depends", {"case": "CASE-7", "user": "Hansini"})
        out["broken"] = await call("broken", {"book": "BOOK-1"})
    return out


INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "1"}}}
ACCEPT = {"accept": "application/json, text/event-stream"}


def http_view(app):
    out = {}
    with TestClient(app, base_url="http://localhost") as c:
        out["GET /stock without key"] = c.get("/stock/BOOK-1").status_code
        out["GET /stock with key"] = c.get("/stock/BOOK-1", headers={"x-api-key": KEY}).status_code
        out["openapi paths"] = sorted(c.get("/openapi.json").json()["paths"])
        out["POST /mcp localhost"] = c.post("/mcp", json=INIT, headers=ACCEPT).status_code
        out["POST /mcp other host"] = c.post("/mcp", json=INIT, headers={**ACCEPT, "host": "store.example"}).status_code
        out["POST /mcp other origin"] = c.post("/mcp", json=INIT, headers={**ACCEPT, "origin": "https://other.example"}).status_code
        out["GET /mcp"] = c.get("/mcp").status_code
    return out


if __name__ == "__main__":
    out = {"fastapi": fastapi.__version__, "fastmcp": fastmcp.__version__, "python": sys.version.split()[0]}
    out["client, no auth configured"] = asyncio.run(as_client(build()))
    LOG.clear()
    out["http, no auth configured"] = http_view(build())
    out["middleware saw"] = [list(x) for x in LOG]
    auth = lambda: StaticTokenVerifier(tokens={TOKEN: {"client_id": "Jenya", "scopes": []}})
    out["http, auth configured"] = http_view(build(auth()))
    out["client with token"] = asyncio.run(as_client(build(auth()), TOKEN))["get_stock without a key"]
    print(json.dumps(out, indent=1))
