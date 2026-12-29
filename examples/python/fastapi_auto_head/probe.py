"""What a HEAD request does in the installed FastAPI version. Author: Sandeep Belgavi.

Everything runs inside this process. Run: python probe.py > measured_VERSION.json
"""
import json
import secrets
import time
from importlib.metadata import version

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.testclient import TestClient

KEY = secrets.token_hex(8)
log = []


def note(name):
    def dependency():
        log.append(name)
    return dependency


def build():
    app = FastAPI()
    links = {"once": "label.pdf"}

    @app.middleware("http")
    async def key_for_get(request: Request, call_next):
        # The mistake under test: the rule names one method instead of the path.
        if request.url.path.startswith("/private") and request.method == "GET" and request.headers.get("x-key") != KEY:
            return JSONResponse({"detail": "key required"}, status_code=401)
        return await call_next(request)

    @app.get("/cases", dependencies=[Depends(note("dependency"))])
    def cases(background: BackgroundTasks):
        log.append("handler")
        background.add_task(log.append, "background task")
        return ["CASE-2001", "CASE-2002"]

    @app.get("/links/{name}")
    def one_time_link(name: str):
        log.append("handler")
        if name not in links:
            raise HTTPException(410, "link already used")
        return {"file": links.pop(name)}

    @app.get("/private/cases/{case}")
    def private_case(case: str):
        log.append("handler")
        if case != "CASE-2001":
            raise HTTPException(404)
        return {"case": case, "note": "x" * 40}

    @app.get("/export")
    def export():
        def rows():
            log.append("first row read")
            yield "id\n"
            yield "1\n"
        log.append("handler")
        return StreamingResponse(rows(), media_type="text/csv")

    @app.get("/slow")
    def slow():
        log.append("handler")
        time.sleep(0.3)
        return {"rows": 1}

    @app.get("/books")
    def books():
        log.append("GET handler")
        return []

    @app.head("/books")
    def books_head():
        log.append("HEAD handler")
        return Response(headers={"x-total": "120"})

    @app.post("/orders")
    def orders():
        return {}

    @app.post("/form", status_code=205)
    def form():
        return None

    return app


def call(client, method, path, **headers):
    log.clear()
    r = client.request(method, path, headers=headers)
    keep = {k: r.headers[k] for k in ("content-length", "content-type", "allow", "x-total") if k in r.headers}
    return {"status": r.status_code, "body_bytes": len(r.content), "headers": keep, "ran": list(log)}


def main():
    client = TestClient(build())
    out = {"fastapi": version("fastapi"), "starlette": version("starlette"), "requests": {}}
    q = out["requests"]
    q["GET /cases"] = call(client, "GET", "/cases")
    q["HEAD /cases"] = call(client, "HEAD", "/cases")
    q["HEAD /links/once, then GET"] = [call(client, "HEAD", "/links/once"), call(client, "GET", "/links/once")]
    q["GET /private/cases/CASE-2001 without key"] = call(client, "GET", "/private/cases/CASE-2001")
    q["HEAD /private/cases/CASE-2001 without key"] = call(client, "HEAD", "/private/cases/CASE-2001")
    q["HEAD /private/cases/CASE-9999 without key"] = call(client, "HEAD", "/private/cases/CASE-9999")
    q["HEAD /export"] = call(client, "HEAD", "/export")
    t = time.perf_counter()
    q["HEAD /slow"] = call(client, "HEAD", "/slow")
    q["HEAD /slow"]["waited_for_the_handler"] = time.perf_counter() - t >= 0.3
    q["HEAD /books"] = call(client, "HEAD", "/books")
    q["HEAD /orders"] = call(client, "HEAD", "/orders")
    q["DELETE /cases"] = call(client, "DELETE", "/cases")
    q["POST /form"] = call(client, "POST", "/form")
    out["openapi methods of /cases"] = sorted(client.get("/openapi.json").json()["paths"]["/cases"])
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
