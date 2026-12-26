"""Time route lookup in FastAPI for flat and grouped applications, and compare the answers.

Author: Sandeep Belgavi. Usage: python probe.py out.json
Run it once per FastAPI version (separate virtual environments), then compare the two files.
"""
import asyncio
import json
import statistics
import sys
import time

import fastapi
import starlette
from fastapi import APIRouter, FastAPI

GROUPS, PER_GROUP = 60, 10


def handler_factory(name):
    async def handler():
        return {"route": name}
    return handler


def flat_app():
    app = FastAPI(openapi_url=None)
    for g in range(GROUPS):
        for r in range(PER_GROUP):
            app.get(f"/g{g:02d}/r{r}")(handler_factory(f"g{g:02d}r{r}"))
    return app


def grouped_app():
    app = FastAPI(openapi_url=None)
    for g in range(GROUPS):
        router = APIRouter()
        for r in range(PER_GROUP):
            router.get(f"/r{r}")(handler_factory(f"g{g:02d}r{r}"))
        app.include_router(router, prefix=f"/g{g:02d}")
    return app


def unprefixed_app():
    """Routers included without a prefix; each route carries its own full path."""
    app = FastAPI(openapi_url=None)
    for g in range(GROUPS):
        router = APIRouter()
        for r in range(PER_GROUP):
            router.get(f"/g{g:02d}/r{r}")(handler_factory(f"g{g:02d}r{r}"))
        app.include_router(router)
    return app


def dynamic_app():
    """Every router starts with a path parameter, so no literal prefix separates them."""
    app = FastAPI(openapi_url=None)
    for g in range(GROUPS):
        router = APIRouter()
        for r in range(PER_GROUP):
            router.get(f"/g{g:02d}/r{r}")(handler_factory(f"g{g:02d}r{r}"))
        app.include_router(router, prefix="/{tenant}")
    return app


async def call(app, path, method="GET"):
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method,
             "path": path, "raw_path": path.encode(), "root_path": "", "scheme": "http",
             "query_string": b"", "headers": [], "client": ("127.0.0.1", 1), "server": ("127.0.0.1", 80)}
    await app(scope, receive, send)
    start = sent[0]
    allow = dict(start["headers"]).get(b"allow", b"").decode()
    return start["status"], allow, b"".join(m.get("body", b"") for m in sent[1:]).decode()


async def timed(app, path, rounds=5, n=30):
    await call(app, path)
    samples = []
    for _ in range(rounds):
        t = time.perf_counter()
        for _ in range(n):
            await call(app, path)
        samples.append((time.perf_counter() - t) / n * 1e6)
    return round(min(samples), 1), round(statistics.median(samples), 1)


def pin(cpu=2):
    """Keep the process on one core on Windows, so the scheduler cannot move it to a slower one mid-run."""
    if sys.platform == "win32":
        import ctypes
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetProcessAffinityMask.argtypes = (ctypes.c_void_p, ctypes.c_size_t)
        assert k.SetProcessAffinityMask(k.GetCurrentProcess(), 1 << cpu)


async def main(out):
    pin()
    shapes = {"flat": (flat_app, ""), "grouped": (grouped_app, ""),
              "unprefixed": (unprefixed_app, ""), "dynamic": (dynamic_app, "/acme")}
    result = {"fastapi": fastapi.__version__, "starlette": starlette.__version__,
              "python": sys.version.split()[0], "routes": GROUPS * PER_GROUP, "timing_us": {}, "answers": {}}
    for name, (build, lead) in shapes.items():
        app = build()
        t = time.perf_counter()
        await call(app, f"{lead}/g30/r5")
        first = round((time.perf_counter() - t) * 1e3, 1)
        paths = {"early": f"{lead}/g00/r0", "late": f"{lead}/g59/r9", "missing": f"{lead}/nowhere/r9",
                 "missing_in_group": f"{lead}/g30/r99"}
        result["timing_us"][name] = {"first_request_ms": first}
        for label, path in paths.items():
            best, median = await timed(app, path)
            result["timing_us"][name][label] = {"best": best, "median": median}
        result["answers"][name] = [
            [m, p, *(await call(app, p, m))] for m in ("GET", "POST")
            for p in (f"{lead}/g00/r0", f"{lead}/g59/r9", f"{lead}/g59/r9/", f"{lead}/g30/r99", f"{lead}/G59/r9", "/", f"{lead}//g59/r9")]
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    print(json.dumps(result["timing_us"], indent=1))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "measured.json"))
