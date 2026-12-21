"""Host and Origin checks of the MCP Python SDK, measured request by request.

Author: Sandeep Belgavi. Original teaching example for aicassindra.com.

Runs the SDK's own TransportSecurityMiddleware.validate_request on synthetic requests built
directly as ASGI scopes, so duplicate headers reach the check exactly as a server would see them.
No network, no model and no credentials are used. Run it once per installed SDK version.
"""
import asyncio
import json
import sys
from importlib.metadata import version

from starlette.requests import Request

from mcp.server.transport_security import TransportSecurityMiddleware, TransportSecuritySettings

SETTINGS = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=["127.0.0.1:*", "localhost:*"],
    allowed_origins=["http://localhost:*", "http://127.0.0.1:*", "vscode-webview://*"],
)

# name, list of (header, value) pairs; every request is a POST with a JSON body type.
CASES = [
    ("plain local", [("host", "127.0.0.1:8000"), ("origin", "http://localhost:6274")]),
    ("no origin", [("host", "localhost:8000")]),
    ("upper-case host", [("host", "LOCALHOST:8000")]),
    ("upper-case origin", [("host", "localhost:8000"), ("origin", "HTTP://LOCALHOST:6274")]),
    ("non-numeric port", [("host", "localhost:evil.example")]),
    ("empty port", [("host", "localhost:")]),
    ("foreign host", [("host", "evil.example:8000")]),
    ("foreign origin", [("host", "localhost:8000"), ("origin", "http://evil.example")]),
    ("two hosts, allowed first", [("host", "localhost:8000"), ("host", "evil.example")]),
    ("two hosts, foreign first", [("host", "evil.example"), ("host", "localhost:8000")]),
    ("two origins, allowed first", [("host", "localhost:8000"), ("origin", "http://localhost:6274"), ("origin", "http://evil.example")]),
    ("extension origin", [("host", "localhost:8000"), ("origin", "vscode-webview://4f2a")]),
]


def request(headers):
    raw = [(k.encode("latin-1"), v.encode("latin-1")) for k, v in headers]
    raw.append((b"content-type", b"application/json"))
    scope = {"type": "http", "method": "POST", "path": "/mcp", "headers": raw, "query_string": b""}
    return Request(scope)


async def run(settings=SETTINGS):
    middleware = TransportSecurityMiddleware(settings)
    rows = []
    for name, headers in CASES:
        response = await middleware.validate_request(request(headers), is_post=True)
        rows.append({"case": name, "status": 200 if response is None else response.status_code})
    return rows


def main():
    rows = asyncio.run(run())
    sdk = version("mcp")
    if "--json" in sys.argv:
        print(json.dumps({"mcp": sdk, "rows": rows}))
        return
    print(f"mcp {sdk}")
    for r in rows:
        verdict = "accepted" if r["status"] == 200 else f"rejected {r['status']}"
        print(f"  {r['case']:<28} {verdict}")


if __name__ == "__main__":
    main()
