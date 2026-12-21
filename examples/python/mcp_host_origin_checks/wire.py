"""Send raw HTTP/1.1 requests with duplicate Host or Origin headers to a local uvicorn server.

Author: Sandeep Belgavi. Original teaching example for aicassindra.com.

The ASGI app applies the SDK's TransportSecurityMiddleware and answers 200 when the check passes,
so the status line shows whether the HTTP server let the duplicate through and what the check did.
Loopback only; the server stops when the script ends.
"""
import asyncio
import socket
import threading
import time
from importlib.metadata import version

import uvicorn
from starlette.requests import Request
from starlette.responses import Response

from mcp.server.transport_security import TransportSecurityMiddleware, TransportSecuritySettings

SETTINGS = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=["127.0.0.1:*", "localhost:*"],
    allowed_origins=["http://localhost:*"],
)
CHECK = TransportSecurityMiddleware(SETTINGS)


async def app(scope, receive, send):
    if scope["type"] != "http":
        return
    request = Request(scope, receive)
    error = await CHECK.validate_request(request, is_post=True)
    response = error or Response("ok " + ",".join(request.headers.getlist("host")), status_code=200)
    await response(scope, receive, send)


REQUESTS = {
    "one host": "Host: localhost:{port}\r\n",
    "host twice, allowed first": "Host: localhost:{port}\r\nHost: evil.example\r\n",
    "origin twice, allowed first": "Host: localhost:{port}\r\nOrigin: http://localhost:6274\r\nOrigin: http://evil.example\r\n",
}


def send(port, extra):
    body = b"{}"
    head = ("POST /mcp HTTP/1.1\r\n" + extra.format(port=port) +
            "Content-Type: application/json\r\nContent-Length: 2\r\nConnection: close\r\n\r\n")
    with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
        s.sendall(head.encode("latin-1") + body)
        data = b""
        while chunk := s.recv(4096):
            data += chunk
    return data.split(b"\r\n", 1)[0].decode("latin-1")


def main():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error", lifespan="off")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    print(f"mcp {version('mcp')}, uvicorn {version('uvicorn')}, h11 {version('h11')}")
    for name, extra in REQUESTS.items():
        print(f"  {name:<30} {send(port, extra)}")
    server.should_exit = True
    thread.join(5)


if __name__ == "__main__":
    main()
