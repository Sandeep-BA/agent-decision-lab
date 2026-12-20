"""Ask the installed pydantic-ai release which spellings of a blocked or allowed address it lets through.

Author: Sandeep Belgavi. A server on this machine is the only host contacted; it listens on all interfaces while the probe runs. It calls a private helper, so it is a probe, not an API.
usage: python measure.py
"""
from __future__ import annotations

import os
os.environ.setdefault('PYDANTIC_AI_NO_BANNER', '1')

import asyncio
import platform
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib.metadata import version

from pydantic_ai._ssrf import safe_download

V4 = ['127.0.0.1', '127.1', '2130706433', '0x7f.0.0.1', '0177.0.0.1', '[::ffff:127.0.0.1]', '[::ffff:7f00:1]', 'localhost']


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header('Content-Length', '2'); self.end_headers(); self.wfile.write(b'ok')

    def log_message(self, *args):
        pass


class DualStack(HTTPServer):
    address_family = socket.AF_INET6

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)  # so ::ffff:127.0.0.1 reaches it too
        super().server_bind()


async def verdict(host: str, port: int, **lists) -> str:
    try:
        r = await safe_download(f'http://{host}:{port}/', **{'allow_local': True, 'timeout': 5, **lists})
        return 'fetched' if r.status_code == 200 else str(r.status_code)
    except ValueError as e:
        text = str(e)
        return 'blocked' if text.startswith('Domain') and 'is blocked' in text else 'not on allow list' if 'not in the allowed' in text else 'passed the list, then no DNS answer' if 'DNS' in text else 'refused by the private address check' if 'rivate' in text else 'other: ' + text[:60]
    except Exception as e:  # the list check passed and the connection itself failed
        return f'passed the list, then {type(e).__name__}'


async def main() -> None:
    server = DualStack(('::', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_port
    print('pydantic-ai-slim', version('pydantic-ai-slim'), 'on', platform.system())
    print(f"{'host in the URL':<22} {'blocked_domains':<37} allowed_domains   (both lists: 127.0.0.1)")
    for host in V4:
        b = await verdict(host, port, blocked_domains=['127.0.0.1'])
        a = await verdict(host, port, allowed_domains=['127.0.0.1'])
        print(f'{host:<22} {b:<37} {a}')
    r = await verdict('[::ffff:127.0.0.1]', port, blocked_domains=['192.0.2.1'], allow_local=False)
    print('allow_local=False, [::ffff:127.0.0.1], list does not name it:', r)
    server.shutdown()


asyncio.run(main())
