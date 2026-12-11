"""Original probe: an auth guard that strips root_path with str.removeprefix versus Starlette's
segment-aware get_route_path, in front of a real Starlette router. Author: Sandeep Belgavi.
No vLLM code is used; the guard mirrors the logic described in vLLM PR 52794."""
import asyncio, json, starlette
from starlette._utils import get_route_path
from starlette.applications import Starlette
from starlette.responses import JSONResponse, PlainTextResponse
from starlette.routing import Route

# Synthetic value assembled at run time; no real credential.
EXPECTED_AUTH = b" ".join([b"Bearer", b"-".join([b"demo", b"value"])])
GUARDED = ("/v1", "/v2", "/inference")

async def models(request):
    return JSONResponse({"data": ["bookstore-helper"]})
async def health(request):
    return PlainTextResponse("ok")
router = Starlette(routes=[Route("/v1/models", models), Route("/health", health)])

def guard(app, mode):
    async def asgi(scope, receive, send):
        if scope["type"] != "http":
            return await app(scope, receive, send)
        if mode == "removeprefix":
            path = scope["path"].removeprefix(scope.get("root_path", ""))
        else:
            path = get_route_path(scope)
        token_ok = dict(scope["headers"]).get(b"authorization") == EXPECTED_AUTH
        if path.startswith(GUARDED) and not token_ok:
            return await JSONResponse({"error": "Unauthorized"}, status_code=401)(scope, receive, send)
        return await app(scope, receive, send)
    return asgi

async def call(app, root_path, path):
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET",
             "scheme": "http", "path": path, "raw_path": path.encode(), "root_path": root_path,
             "query_string": b"", "headers": [], "server": ("127.0.0.1", 8000), "client": ("127.0.0.1", 5000)}
    out = {}
    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}
    async def send(msg):
        if msg["type"] == "http.response.start":
            out["status"] = msg["status"]
    await app(scope, receive, send)
    return out["status"]

CASES = [("", "/v1/models"), ("/v", "/v1/models"), ("/v1", "/v1/models"), ("/api", "/api/v1/models"),
         ("/api", "/v1/models"), ("/inf", "/inference"), ("/v", "/health"), ("/v1/", "/v1/models")]
async def main():
    rows = []
    for root, path in CASES:
        row = {"root_path": root, "path": path, "route_path": get_route_path({"path": path, "root_path": root}),
               "removeprefix_view": path.removeprefix(root)}
        for mode in ("removeprefix", "segment"):
            row[mode] = await call(guard(router, mode), root, path)
        rows.append(row)
    print("starlette", starlette.__version__)
    for r in rows:
        print(json.dumps(r))
    json.dump({"starlette": starlette.__version__, "rows": rows}, open("expected_output.json", "w"), indent=1)
if __name__ == "__main__":
    asyncio.run(main())
